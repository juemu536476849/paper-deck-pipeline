# -*- coding: utf-8 -*-
"""zcite —— 把 Markdown 稿件里的 [@条目键] 变成带 Zotero 域代码的 Word 文档。

用法:
    python zcite.py 稿件.md -o 论文.docx
    python zcite.py 稿件.md -o 论文.docx --style gbt7714-2015-bilingual
    python zcite.py 稿件.md -o 论文.docx --static          # 不写域，纯文本
    python zcite.py 稿件.md -o 论文.docx --dry-run         # 只打印排版结果

稿件写法:
    # 标题
    （副标题，可省略；以「（」开头的第一行当作副标题）

    ## 1 引言
    正文段落，引用写在这里[@L7VMVRE9]。多篇一起引[@L7VMVRE9; @DT8ERIVS]。
    参考文献表由脚本自动生成，不要手写。

依赖: Zotero 正在运行（本地 API 23119）、node、python-docx。
"""
import argparse
import json
import os
import random
import re
import shutil
import sqlite3
import string
import subprocess
import sys
import tempfile
import urllib.request

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "http://127.0.0.1:23119/api/users/0"
CITE_RE = re.compile(r"\[@([^\]]+)\]")


# ---------------------------------------------------------------- Zotero 数据
def fetch_items():
    """从 Zotero 本地 API 取全部顶层条目（CSL-JSON），返回 key -> item。缺刊名时自动用 Crossref 补全。"""
    url = f"{API}/items/top?limit=100&format=csljson"
    req = urllib.request.Request(url, headers={"Zotero-API-Version": "3"})
    with urllib.request.urlopen(req, timeout=20) as r:
        items = json.load(r)
    out = {}
    import urllib.parse as _up
    import time as _time
    import ssl as _ssl
    ctx = _ssl._create_unverified_context()
    for it in items:
        if not it.get("container-title") and it.get("DOI"):
            try:
                doi = it["DOI"]
                cr_url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
                cr_req = urllib.request.Request(cr_url, headers={"User-Agent": "zotero-cite/1.0"})
                with urllib.request.urlopen(cr_req, context=ctx, timeout=15) as cr_r:
                    cr = json.load(cr_r)["message"]
                it["container-title"] = (cr.get("container-title") or [""])[0]
                if not it.get("volume"):
                    it["volume"] = cr.get("volume", "")
                if not it.get("issue"):
                    it["issue"] = cr.get("issue", "")
                if not it.get("page"):
                    it["page"] = cr.get("page", "")
                _time.sleep(0.5)
            except Exception as e:
                print(f"[Crossref补全失败 {it.get('DOI')}: {e}]", file=sys.stderr)
        out[it["id"].split("/")[-1]] = it
    return out


def item_ids():
    """key -> 数字 itemID（Zotero 域里要用）。"""
    src = ""
    env_dir = os.environ.get("ZOTERO_DATADIR")
    candidates = []
    if env_dir:
        candidates.append(os.path.join(os.path.expanduser(env_dir), "zotero.sqlite"))
    candidates += [
        os.path.expanduser(r"~\Zotero\zotero.sqlite"),
        os.path.expanduser(r"~\Documents\Zotero\zotero.sqlite"),
        os.path.expanduser(r"~\Library\Application Support\Zotero\zotero.sqlite"),
        os.path.expanduser(r"~\AppData\Roaming\Zotero\zotero.sqlite"),
    ]
    for c in candidates:
        if os.path.exists(c):
            src = c
            break
    if not src:
        src = candidates[-1]
    tmp = os.path.join(tempfile.gettempdir(), "zcite_map.sqlite")
    try:
        shutil.copyfile(src, tmp)
    except OSError as e:
        print(f"[警告] 读不到 {src}（{e}），条目 id 将写成 0；"
              f"若 Word 里 Refresh 解析不到条目，请改指真实数据目录。见 SKILL.md 症状 A",
              file=sys.stderr)
        return {}
    con = sqlite3.connect(tmp)
    try:
        mapping = dict(con.execute("select key, itemID from items").fetchall())
    finally:
        con.close()
    if not mapping:
        print(f"[警告] {src} 的 items 表是空的（可能不是活动库），条目 id 将写成 0；"
              f"见 SKILL.md 症状 A", file=sys.stderr)
    return mapping


def load_style(alias):
    with open(os.path.join(SKILL_DIR, "styles.json"), encoding="utf-8") as f:
        styles = json.load(f)
    if alias not in styles:
        sys.exit(f"未知样式 {alias!r}，可选: {', '.join(styles)}")
    st = dict(styles[alias])
    st["csl"] = os.path.join(SKILL_DIR, st["csl"])
    return st


# ---------------------------------------------------------------- 稿件解析
def parse_manuscript(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    title, subtitle, blocks = None, None, []
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            blocks.append(("blank", ""))
            continue
        if line.startswith("# "):
            title = line[2:].strip()
            blocks.append(("title", title))
        elif line.startswith("## "):
            blocks.append(("heading", line[3:].strip()))
        elif line.startswith("### "):
            blocks.append(("heading3", line[4:].strip()))
        elif subtitle is None and title is not None and blocks_of(blocks, "title") \
                and not blocks_of(blocks, "subtitle") and line.startswith(("（", "(")):
            subtitle = line.strip()
            blocks.append(("subtitle", subtitle))
        else:
            blocks.append(("body", line.strip()))
    return blocks


def blocks_of(blocks, kind):
    return [b for b in blocks if b[0] == kind]


def collect_clusters(blocks):
    """按出现顺序收集引文簇（每簇 = 一个 [@k1; @k2]）。"""
    clusters = []
    for kind, text in blocks:
        if kind != "body":
            continue
        for m in CITE_RE.finditer(text):
            keys = [k.strip().lstrip("@").strip() for k in m.group(1).split(";")]
            clusters.append([k for k in keys if k])
    return clusters


# ---------------------------------------------------------------- 排版
def run_citeproc(style, items, clusters, workdir):
    node_items = [items[k] for k in {k for cl in clusters for k in cl}]
    by_id = {it["id"]: it for it in node_items}
    job = {
        "styleCsl": style["csl"],
        "lang": style.get("lang", "zh-CN"),
        "items": list(by_id.values()),
        "clusters": [[items[k]["id"] for k in cl] for cl in clusters],
    }
    job_path = os.path.join(workdir, "job.json")
    out_path = os.path.join(workdir, "out.json")
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)

    script = os.path.join(SKILL_DIR, "scripts", "format.js")
    r = subprocess.run(["node", script, job_path, out_path], capture_output=True, text=True,
                       encoding="utf-8")
    if r.returncode != 0:
        sys.exit("citeproc 失败:\n" + (r.stderr or r.stdout))
    with open(out_path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- docx 组装
def set_font(run, size, east="宋体", latin="Times New Roman"):
    run.font.name = latin
    run.font.size = Pt(size)
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), east)


def fld(paragraph, kind):
    run = paragraph.add_run()
    el = OxmlElement("w:fldChar")
    el.set(qn("w:fldCharType"), kind)
    run._element.append(el)


def instr(paragraph, text):
    run = paragraph.add_run()
    el = OxmlElement("w:instrText")
    el.set(qn("xml:space"), "preserve")
    el.text = text
    run._element.append(el)


def add_doc_vars(doc, data_json, chunk=250):
    settings = doc.settings.element
    doc_vars = OxmlElement("w:docVars")
    for i in range(0, len(data_json), chunk):
        el = OxmlElement("w:docVar")
        el.set(qn("w:name"), f"ZOTERO_PREF_{i // chunk + 1}")
        el.set(qn("w:val"), data_json[i:i + chunk])
        doc_vars.append(el)
    successors = ("w:rsids", "m:mathPr", "w:attachedSchema", "w:themeFontLang",
                  "w:clrSchemeMapping", "w:doNotIncludeSubdocsInStats",
                  "w:doNotAutoCompressPictures", "w:forceUpgrade", "w:captions",
                  "w:readModeInkLockDown", "w:smartTagType", "sl:schemaLibrary",
                  "w:shapeDefaults", "w:doNotEmbedSmartTags", "w:decimalSymbol",
                  "w:listSeparator")
    settings.insert_element_before(doc_vars, *successors)


def build_docx(blocks, clusters, formatted, items, style, out_path, with_fields=True):
    ids = item_ids() if with_fields else {}
    cit_strings = formatted["citations"]
    bib = formatted["bibliography"]

    doc = Document()
    sec = doc.sections[0]
    sec.left_margin, sec.right_margin = Cm(3.0), Cm(3.0)
    sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    session_id = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(8))
    cluster_i = 0

    for kind, text in blocks:
        if kind == "blank":
            continue
        if kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text)
            r.bold = True
            set_font(r, 18, east="黑体")
            continue
        if kind == "subtitle":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(12)
            set_font(p.add_run(text), 9.5, east="楷体")
            continue
        if kind in ("heading", "heading3"):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(text)
            r.bold = True
            set_font(r, 14 if kind == "heading" else 12, east="黑体")
            continue

        # 正文段落：把 [@...] 拆成普通文本 + 引注
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.first_line_indent = Pt(24)
        pos = 0
        for m in CITE_RE.finditer(text):
            if m.start() > pos:
                set_font(p.add_run(text[pos:m.start()]), 12)
            keys = [k.strip().lstrip("@").strip() for k in m.group(1).split(";")]
            keys = [k for k in keys if k]
            cite_text = cit_strings[cluster_i]
            if with_fields:
                cit = {
                    "citationID": "".join(random.choice(string.ascii_letters + string.digits)
                                          for _ in range(8)),
                    "properties": {"formattedCitation": cite_text, "plainCitation": cite_text,
                                   "noteIndex": 0},
                    "citationItems": [
                        {"id": ids.get(k, 0), "uris": [items[k]["id"]], "itemData": items[k]}
                        for k in keys
                    ],
                    "schema": "https://github.com/citation-style-language/schema/raw/master/csl-citation.json",
                }
                instr_text = "ADDIN ZOTERO_ITEM CSL_CITATION " + json.dumps(
                    cit, ensure_ascii=False, separators=(",", ":"))
                fld(p, "begin")
                instr(p, instr_text)
                fld(p, "separate")
            run = p.add_run(cite_text)
            set_font(run, 12)
            run.font.superscript = True
            if with_fields:
                fld(p, "end")
            cluster_i += 1
            pos = m.end()
        if pos < len(text):
            set_font(p.add_run(text[pos:]), 12)

    # ---- 参考文献 ----
    doc.add_page_break()
    hp = doc.add_paragraph()
    hp.paragraph_format.space_after = Pt(6)
    hr = hp.add_run("参考文献")
    hr.bold = True
    set_font(hr, 12, east="黑体")

    indent = Cm(0.95)
    first = None
    for i, entry in enumerate(bib):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.left_indent = indent
        pf.first_line_indent = -indent
        pf.space_after = Pt(0)
        pf.line_spacing = 1.25
        pf.tab_stops.add_tab_stop(indent, WD_TAB_ALIGNMENT.LEFT)
        if i == 0 and with_fields:
            fld(p, "begin")
            instr(p, 'ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY')
            fld(p, "separate")
            first = p
        set_font(p.add_run(entry), 10.5)

    if with_fields and first is not None:
        fld(doc.paragraphs[-1], "end")
        doc_data = {
            "style": {"styleID": style["styleID"], "locale": "",
                      "hasBibliography": True, "bibliographyStyleHasBeenSet": False},
            "prefs": {"fieldType": "Field", "noteType": 0, "delayCitationUpdates": False,
                      "automaticJournalAbbreviations": False},
            "sessionID": session_id,
            "zoteroVersion": "10.0.7",
            "dataVersion": 4,
        }
        add_doc_vars(doc, json.dumps(doc_data, ensure_ascii=False, separators=(",", ":")))

    doc.save(out_path)


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="把 Markdown 稿件变成带 Zotero 域代码的 docx")
    ap.add_argument("manuscript")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--style", default="gbt7714-2015-bilingual")
    ap.add_argument("--static", action="store_true", help="不写域代码，只排静态文本")
    ap.add_argument("--dry-run", action="store_true", help="只打印排版结果")
    args = ap.parse_args()

    style = load_style(args.style)
    blocks = parse_manuscript(args.manuscript)
    clusters = collect_clusters(blocks)
    if not clusters:
        sys.exit("稿件里没有找到 [@条目键] 形式的引用")

    items = fetch_items()
    missing = sorted({k for cl in clusters for k in cl if k not in items})
    if missing:
        sys.exit(
            "这些条目键在 Zotero 库里找不到: " + ", ".join(missing)
            + f"\n（已取到 {len(items)} 条顶层条目；若你的库超过 100 条，"
              f"可能是 fetch_items 的 limit=100 截断，见 SKILL.md 症状 B）"
        )

    workdir = tempfile.mkdtemp(prefix="zcite_")
    formatted = run_citeproc(style, items, clusters, workdir)

    if args.dry_run:
        print(json.dumps(formatted, ensure_ascii=False, indent=2))
        return

    build_docx(blocks, clusters, formatted, items, style, args.out,
               with_fields=not args.static)
    print(f"已生成 {args.out}（{len(clusters)} 处引注，{len(formatted['bibliography'])} 条参考文献，"
          f"样式: {formatted['styleName']}）")
    if not args.static:
        print("文档内含 Zotero 域代码；在装好 Zotero 插件的 Word 里点 Refresh 即可重编号。")


if __name__ == "__main__":
    main()
