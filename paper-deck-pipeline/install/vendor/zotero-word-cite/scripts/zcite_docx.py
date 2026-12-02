# -*- coding: utf-8 -*-
"""zcite_docx —— 直接在现有 Word 文档里把 [@条目键] 换成 Zotero 域。

与 zcite.py（从 Markdown 生成新文档）不同，这个脚本**原地改**已有的 .docx：
插图、表格、页眉页脚、化学式上下标、字体字号全部保持不动，只替换引注标记
并在文末补一个 ZOTERO_BIBL 文献表。

用法:
    python zcite_docx.py 论文.docx                     # 另存 *_cited.docx
    python zcite_docx.py 论文.docx -o 输出.docx
    python zcite_docx.py 论文.docx --drop-refs         # 先删掉旧的「参考文献」整节
    python zcite_docx.py 论文.docx --dry-run           # 只列出将替换的标记

稿件要求：正文里用 [@KEY] 或 [@KEY1; @KEY2] 标出引注位置（KEY 为 Zotero 条目 8 位 key）。
"""
import argparse
import copy
import json
import os
import random
import re
import string
import sys
import tempfile

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zcite as zc  # noqa: E402

CITE_RE = re.compile(r"\[@([^\]]+)\]")
REF_HEADINGS = {"参考文献", "參考文獻", "References", "REFERENCES", "文献"}


# ------------------------------------------------------------------ 段落遍历
def iter_paragraphs(doc):
    """正文、表格、页眉页脚里的全部段落，去重后按出现顺序。"""
    seen = set()

    def walk(container):
        for p in container.paragraphs:
            key = id(p._element)
            if key in seen:
                continue
            seen.add(key)
            yield p

    yield from walk(doc)
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                yield from walk(cell)
    for sec in doc.sections:
        for part in (sec.header, sec.first_page_header, sec.footer, sec.first_page_footer):
            try:
                yield from walk(part)
            except Exception:
                pass


def direct_runs(p):
    return [r for r in p._element if r.tag == qn("w:r")]


def run_text(r):
    return "".join(t.text or "" for t in r.iter(qn("w:t")))


def para_text(p):
    return "".join(run_text(r) for r in direct_runs(p))


def set_run_text(r, text):
    ts = list(r.iter(qn("w:t")))
    if not ts:
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        r.append(t)
        ts = [t]
    ts[0].text = text
    ts[0].set(qn("xml:space"), "preserve")
    for extra in ts[1:]:
        extra.getparent().remove(extra)


def split_run(r, offset):
    """在 offset 处把 run 拆成左右两个并返回 (left, right)。"""
    full = run_text(r)
    left, right = copy.deepcopy(r), copy.deepcopy(r)
    set_run_text(left, full[:offset])
    set_run_text(right, full[offset:])
    parent = r.getparent()
    idx = list(parent).index(r)
    parent.remove(r)
    parent.insert(idx, right)
    parent.insert(idx, left)
    return left, right


def superscript_rpr(src_rpr):
    """复制原 run 的 rPr，并强制加上上标。"""
    if src_rpr is None:
        return '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'
    xml = src_rpr.xml
    if "<w:vertAlign" in xml:
        xml = re.sub(r"<w:vertAlign[^/]*/>", '<w:vertAlign w:val="superscript"/>', xml)
    else:
        xml = xml.replace("</w:rPr>", '<w:vertAlign w:val="superscript"/></w:rPr>')
    return xml


def field_elements(instr, result, rpr_xml):
    """begin / instrText / separate / 结果 / end 五个 run。"""
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    xml = (
        f'<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:instrText xml:space="preserve">{esc(instr)}</w:instrText></w:r>'
        f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        f'<w:r>{rpr_xml}<w:t xml:space="preserve">{esc(result)}</w:t></w:r>'
        f'<w:r><w:fldChar w:fldCharType="end"/></w:r>'
    )
    return list(parse_xml(f'<w:p {nsdecls("w")}>{xml}</w:p>'))


# ------------------------------------------------------------------ 扫描与替换
def scan(doc):
    """按文档顺序收集：[(段落, [(start, end, keys), ...]), ...]"""
    out = []
    for p in iter_paragraphs(doc):
        text = para_text(p)
        ms = list(CITE_RE.finditer(text))
        if not ms:
            continue
        out.append((p, [(m.start(), m.end(),
                         [k.strip().lstrip("@") for k in m.group(1).split(";") if k.strip()])
                        for m in ms]))
    return out


def replace_one(p, start, end, instr, cite_text):
    """把段落里 [start, end) 这段换成 Zotero 域。"""
    runs = direct_runs(p)
    text = "".join(run_text(r) for r in runs)
    if not text[start:end].startswith("[@"):
        return False

    # 定位 start / end 落在哪个 run、哪个偏移
    pos, si, so, ei, eo = 0, None, 0, None, 0
    for i, r in enumerate(runs):
        ln = len(run_text(r))
        if si is None and pos + ln > start:
            si, so = i, start - pos
        if ei is None and pos + ln >= end:
            ei, eo = i, end - pos
        pos += ln
    if si is None or ei is None:
        return False

    # 先拆右边界（索引大的），再拆左边界，避免索引错位
    if eo < len(run_text(direct_runs(p)[ei])):
        split_run(direct_runs(p)[ei], eo)
    if so > 0:
        split_run(direct_runs(p)[si], so)

    # 重新计算被完整覆盖的 run
    runs = direct_runs(p)
    covered, pos = [], 0
    for r in runs:
        ln = len(run_text(r))
        if ln and pos >= start and pos + ln <= end:
            covered.append(r)
        pos += ln
    if not covered:
        return False

    rpr = covered[0].find(qn("w:rPr"))
    rpr_xml = superscript_rpr(rpr)
    parent = covered[0].getparent()
    at = list(parent).index(covered[0])
    for r in covered:
        parent.remove(r)
    for offset, el in enumerate(field_elements(instr, cite_text, rpr_xml)):
        parent.insert(at + offset, el)
    return True


def build_instr(keys, cite_text, items, ids):
    cit = {
        "citationID": "".join(random.choice(string.ascii_letters + string.digits) for _ in range(8)),
        "properties": {"formattedCitation": cite_text, "plainCitation": cite_text, "noteIndex": 0},
        "citationItems": [
            {"id": ids.get(k, 0), "uris": [items[k]["id"]], "itemData": items[k]} for k in keys
        ],
        "schema": "https://github.com/citation-style-language/schema/raw/master/csl-citation.json",
    }
    return "ADDIN ZOTERO_ITEM CSL_CITATION " + json.dumps(cit, ensure_ascii=False,
                                                          separators=(",", ":"))


def drop_refs(doc):
    """删掉文末「参考文献」标题及其后的全部段落。"""
    paras = doc.paragraphs
    idx = None
    for i, p in enumerate(paras):
        if p.text.strip() in REF_HEADINGS:
            idx = i
    if idx is None:
        return False
    for p in paras[idx:]:
        p._element.getparent().remove(p._element)
    return True


def append_bibliography(doc, bib):
    doc.add_page_break()
    hp = doc.add_paragraph()
    hp.paragraph_format.space_after = Pt(6)
    hr = hp.add_run("参考文献")
    hr.bold = True
    zc.set_font(hr, 12, east="黑体")

    indent = Cm(0.95)
    for i, entry in enumerate(bib):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = indent
        pf.first_line_indent = -indent
        pf.space_after = Pt(2)
        pf.line_spacing = 1.25
        if i == 0:
            for kind in ("begin", None, "separate"):
                r = p.add_run()
                if kind is None:
                    el = OxmlElement("w:instrText")
                    el.set(qn("xml:space"), "preserve")
                    el.text = 'ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY'
                else:
                    el = OxmlElement("w:fldChar")
                    el.set(qn("w:fldCharType"), kind)
                r._element.append(el)
        zc.set_font(p.add_run(entry), 10.5)

    r = doc.paragraphs[-1].add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), "end")
    r._element.append(el)


def main():
    ap = argparse.ArgumentParser(description="在现有 Word 文档里把 [@条目键] 换成 Zotero 域")
    ap.add_argument("docx")
    ap.add_argument("-o", "--out")
    ap.add_argument("--style", default="gbt7714-2015-bilingual")
    ap.add_argument("--drop-refs", action="store_true", help="先删除旧的参考文献整节")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    out = args.out or re.sub(r"\.docx$", "", args.docx, flags=re.I) + "_cited.docx"
    style = zc.load_style(args.style)
    doc = Document(args.docx)

    found = scan(doc)
    clusters = [keys for _p, spans in found for _s, _e, keys in spans]
    if not clusters:
        sys.exit("文档里没有找到 [@条目键] 标记")

    items = zc.fetch_items()
    missing = sorted({k for cl in clusters for k in cl if k not in items})
    if missing:
        sys.exit("这些条目键在 Zotero 库里找不到: " + ", ".join(missing)
                 + f"\n（已取到 {len(items)} 条顶层条目）")

    if args.dry_run:
        for i, cl in enumerate(clusters, 1):
            print(f"{i:>3}. {cl}")
        print(f"共 {len(clusters)} 处，涉及 {len({k for cl in clusters for k in cl})} 条文献")
        return

    workdir = tempfile.mkdtemp(prefix="zcite_docx_")
    fmt = zc.run_citeproc(style, items, clusters, workdir)
    ids = zc.item_ids()

    ci, ok = 0, 0
    for p, spans in found:
        strings = fmt["citations"][ci:ci + len(spans)]
        for (start, end, keys), cite_text in zip(reversed(spans), reversed(strings)):
            if replace_one(p, start, end, build_instr(keys, cite_text, items, ids), cite_text):
                ok += 1
        ci += len(spans)
    print(f"成功替换 {ok}/{len(clusters)} 处")

    if args.drop_refs:
        print("删除旧参考文献节:", drop_refs(doc))

    append_bibliography(doc, fmt["bibliography"])

    session_id = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(8))
    doc_data = {
        "style": {"styleID": style["styleID"], "locale": "",
                  "hasBibliography": True, "bibliographyStyleHasBeenSet": False},
        "prefs": {"fieldType": "Field", "noteType": 0, "delayCitationUpdates": False,
                  "automaticJournalAbbreviations": False},
        "sessionID": session_id,
        "zoteroVersion": "10.0.7",
        "dataVersion": 4,
    }
    zc.add_doc_vars(doc, json.dumps(doc_data, ensure_ascii=False, separators=(",", ":")))

    doc.save(out)
    print(f"已保存 {out}（{len(fmt['bibliography'])} 条文献，样式: {fmt['styleName']}）")


if __name__ == "__main__":
    main()
