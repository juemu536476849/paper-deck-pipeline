#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""docx 交付体检：Zotero 域 / 样式纯净度 / 图注（含图注引注上标与一处一篇）/ 字数 / 残留物 / 标题配额与标题写法。

用法:
    python verify_docx.py 07_课程论文/课程论文_样式版.docx
    python verify_docx.py 定稿.docx --template 05_tools/模版_宋体.docx --target 1500
    python verify_docx.py 定稿.docx --contract 03_研究设计/paper-project.json

--contract 指向 paper-project.json：按 requirements.maxMajor 数一级标题、按
requirements.maxMinor 数「每级」二级/三级小标题（无小标题档 maxMinor=0）。
图号连续性与唯一性、标题简短且学术化、参考文献悬挂对齐是常开检查，不依赖契约；
判据来自 heading_rules.py 与 ref_indent.py。

退出码: 0 全通过；1 有 FAIL
"""
import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heading_rules as hr  # noqa: E402
import ref_indent as ri  # noqa: E402

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


CJK = re.compile(r"[\u4e00-\u9fff]")
CAP_RE = re.compile(r"^图\s*(\d+)")
ALLOWED_RPR = {"rStyle", "vertAlign"}
SKIP_STYLES = {"Title", "Heading 1", "Heading 2", "Heading 3", "Caption", "参考文献",
               "标题", "标题 1", "标题 2", "标题 3", "题注"}
STATUS = []


def check(name, ok, detail=""):
    STATUS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    return ok


def local(tag):
    return tag.split("}")[-1]


def heading_level(style_name: str) -> int:
    """Heading 1 / 标题 1 都算一级；不是标题返回 0。"""
    for lvl in (1, 2, 3, 4):
        if style_name in (f"Heading {lvl}", f"标题 {lvl}"):
            return lvl
    return 0


CAP_STYLES = {"Caption", "题注", "图注"}
CITE_INSTR = "ADDIN ZOTERO_ITEM"


def _run_is_sup(r) -> bool:
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        return False
    va = rpr.find(qn("w:vertAlign"))
    return va is not None and va.get(qn("w:val")) == "superscript"


def _run_has_text(r) -> bool:
    return any((t.text or "").strip() for t in r.findall(qn("w:t")))


def _cite_fields(p_el):
    """段落内的 Zotero 引文域：[(引用条数, 结果是否全部上标)]。"""
    fields, in_field, instr, buf = [], False, [], []

    def finish():
        text = "".join(instr)
        if CITE_INSTR not in text:
            return
        items = 0
        if '"citationItems"' in text:
            seg = text.split('"citationItems"', 1)[1].split('"schema"', 1)[0]
            items = len(re.findall(r'"id"\s*:', seg))
        sup = all(_run_is_sup(r) for r in buf if _run_has_text(r))
        fields.append((items, sup))

    for r in list(p_el.iter(qn("w:r"))):
        fld = r.find(qn("w:fldChar"))
        it = r.find(qn("w:instrText"))
        if fld is not None:
            kind = fld.get(qn("w:fldCharType"))
            if kind == "begin":
                in_field, instr, buf = True, [], []
            elif in_field and kind == "separate":
                buf.append(r)
            elif in_field and kind == "end":
                buf.append(r)
                finish()
                in_field = False
            continue
        if in_field:
            buf.append(r)
            if it is not None:
                instr.append(it.text or "")
    return fields


def verify(path: Path, template: Path, target: int, contract: dict | None = None):
    zf = zipfile.ZipFile(path)
    doc_xml = zf.read("word/document.xml").decode("utf-8")

    # --- Zotero 域 ---
    n_cite = doc_xml.count("CSL_CITATION")
    n_bibl = doc_xml.count("CSL_BIBLIOGRAPHY")
    n_begin = doc_xml.count('w:fldCharType="begin"')
    n_sep = doc_xml.count('w:fldCharType="separate"')
    n_end = doc_xml.count('w:fldCharType="end"')
    ids = re.findall(r'"id":\s*(\d+)', doc_xml)
    zero_ids = sum(1 for x in ids if x == "0")

    check("Zotero 引文域存在", n_cite > 0, f"CITATION={n_cite}")
    check("Zotero 文献表唯一", n_bibl == 1, f"BIBLIOGRAPHY={n_bibl}")
    check("域结构完整", n_begin == n_sep == n_end and n_begin > 0,
          f"begin={n_begin} separate={n_sep} end={n_end}")
    check("无 [@KEY] 残留", doc_xml.count("[@") == 0, f"残留={doc_xml.count('[@')}")
    check("itemID 非 0", zero_ids == 0, f"id=0 出现 {zero_ids} 次（Zotero 库未激活或 key 不在库）")

    # --- 残留物 ---
    names = zf.namelist()
    check("无 stylesWithEffects", not any("stylesWithEffects" in n for n in names))
    rels = zf.read("word/_rels/document.xml.rels").decode("utf-8")
    check("rels 无游离引用", "stylesWithEffects" not in rels)

    # --- 段落级 ---
    doc = Document(str(path))
    styles = Counter()
    empty = 0
    caps, figs = [], 0
    rpr_violation = []
    body_chars = 0
    in_ref = False

    for p in doc.paragraphs:
        sname = p.style.name if p.style is not None else ""
        styles[sname] += 1
        text = p.text.strip()

        # 先扫 XML：图片与直接格式（空文本段也可能含图）
        has_br = False
        for ch in p._p.iter():
            tag = local(ch.tag)
            if tag == "pic":
                figs += 1
            elif tag == "br":
                has_br = True
            elif tag == "r":
                rpr = ch.find(qn("w:rPr"))
                if rpr is None:
                    continue
                bad = [local(c.tag) for c in rpr if local(c.tag) not in ALLOWED_RPR]
                if bad:
                    rpr_violation.append((text[:30] or "<无文字>", bad))

        if text == "参考文献" and sname.startswith("Heading"):
            in_ref = True
            continue
        if not text:
            if has_br:
                empty += 1
            continue
        if not in_ref and sname not in SKIP_STYLES:
            body_chars += len(CJK.findall(text))
        m = CAP_RE.match(text)
        if m:
            plain = re.sub(r"\[@[^\]]*\]", "", text)
            plain = re.sub(r"\[\d[\d,\-\s]*\]", "", plain)
            plain = re.sub(r"^图\s*\d+[\.\、\s]*", "", plain)
            caps.append((m.group(1), len(plain.strip())))

    # --- 图号连续且唯一（常开，不依赖契约） ---
    nums = [int(n) for n, _ in caps]
    if nums:
        dup = sorted(n for n, c in Counter(nums).items() if c > 1)
        gaps = sorted(set(range(1, len(nums) + 1)) - set(nums))
        ordered = nums == sorted(nums)
        check("图号连续且唯一", not dup and not gaps and ordered,
              f"图号={nums}"
              + (f"  重号={dup}" if dup else "")
              + (f"  缺号={gaps}" if gaps else "")
              + ("" if ordered else "  编号顺序与出现顺序不一致"))

    # --- 标题配额（只在给了 --contract 时查） ---
    if contract:
        req = contract.get("requirements", {}) or {}
        levels = Counter()
        h2_by_h1 = Counter()
        h3_by_h2 = Counter()
        cur1 = cur2 = 0
        for p in doc.paragraphs:
            lvl = heading_level(p.style.name if p.style is not None else "")
            if not lvl:
                continue
            if p.text.strip() == "参考文献":
                break  # 参考文献标题不算正文一级标题
            levels[lvl] += 1
            if lvl == 1:
                cur1 += 1
                cur2 = 0
            elif lvl == 2:
                h2_by_h1[cur1] += 1
                cur2 += 1
            elif lvl == 3:
                h3_by_h2[(cur1, cur2)] += 1

        max_major = req.get("maxMajor")
        max_minor = req.get("maxMinor")
        if max_major is not None:
            check(f"一级标题 ≤ {max_major}", levels[1] <= max_major,
                  f"一级 {levels[1]} 个")
        if max_minor is not None:
            worst2 = max(h2_by_h1.values()) if h2_by_h1 else 0
            worst3 = max(h3_by_h2.values()) if h3_by_h2 else 0
            overs = []
            if worst2 > max_minor:
                overs.append(f"H2 超限={dict(h2_by_h1)}")
            if worst3 > max_minor:
                overs.append(f"H3 超限={dict(h3_by_h2)}")
            check(f"二级/三级小标题 ≤ {max_minor}/级", not overs,
                  f"二级最多 {worst2}/级、三级最多 {worst3}/级"
                  + ("  " + "；".join(overs) if overs else ""))
        check("无四级及以下标题", levels[4] == 0, f"四级 {levels[4]} 个")
        if req.get("requireFigures") and figs == 0:
            check("契约要求插图", False, "requireFigures=true 但检测到 0 张图")

    # --- 标题简短且学术化（常开，不依赖契约；判据与 lint_language 同源） ---
    bad_headings = []
    for p in doc.paragraphs:
        sname = p.style.name if p.style is not None else ""
        lvl = hr.level_of_style(sname)
        if not lvl or not p.text.strip():
            continue
        issues = hr.analyze(p.text, lvl)
        if issues:
            bad_headings.append((p.text.strip()[:30], hr.summarize(issues)))
    check("标题简短且学术化", not bad_headings,
          f"命中 {len(bad_headings)} 条  {bad_headings[:3]}" if bad_headings else "")

    # --- 参考文献悬挂对齐（常开；判据同源 ref_indent.py） ---
    ref_issues = ri.inspect(doc)
    check("参考文献悬挂对齐（固定磅+制表符）", not ref_issues,
          "；".join(ref_issues[:2]) if ref_issues else "")

    check("无残留手工字体/字号/加粗", not rpr_violation,
          f"违规 run {len(rpr_violation)} 个" + (f" 例: {rpr_violation[0]}" if rpr_violation else ""))
    check("无空段", empty == 0, f"空段={empty}")

    long_caps = [(n, l) for n, l in caps if l > 15]
    check("图注 ≤15 字", not long_caps,
          f"图注 {len(caps)} 条" + (f"  超长={long_caps}" if long_caps else ""))
    check("图与图注数量一致", figs == len(caps), f"图 {figs} 图注 {len(caps)}")

    # --- 图注引注：Zotero 域 + 上标 + 一处一篇 ---
    cap_nosup, cap_multi, body_multi, cap_manual = [], [], [], []
    total_fields = 0
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        sname = p.style.name if p.style is not None else ""
        fields = _cite_fields(p._p)
        total_fields += len(fields)
        if sname in CAP_STYLES or CAP_RE.match(text):
            n_items = sum(n for n, _ in fields)
            if n_items > 1:
                cap_multi.append((text[:20], n_items))
            for _, sup in fields:
                if not sup:
                    cap_nosup.append(text[:20])
            if not fields and re.search(r"\[\d+(?:[,，\-–]\d+)*\]", text):
                cap_manual.append(text[:20])
        else:
            for n, _ in fields:
                if n > 1:
                    body_multi.append((text[:20], n))

    check("图注引注须为 Zotero 上标域", not cap_manual and not cap_nosup,
          (f"手打编号={cap_manual[:3]}" if cap_manual else "")
          + (f"  未上标={cap_nosup[:3]}" if cap_nosup else ""))
    check("图注一处只引一篇", not cap_multi,
          f"并列={cap_multi[:3]}" if cap_multi else "")
    if body_multi:
        share = len(body_multi) / total_fields * 100 if total_fields else 0
        print(f"[WARN] 正文一处引多篇 {len(body_multi)} 处（共 {total_fields} 处 Zotero 引注，"
              f"占 {share:.0f}%）  例: {body_multi[:5]}")

    # --- 两篇并引必须渲染成 [x,x]，不能是 [x][x] ---
    bad_pairs = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if t and re.search(r"\]\s*\[\s*\d", t):
            bad_pairs.append(t[:40])
    check("并引渲染为 [x,x] 不是 [x][x]", not bad_pairs,
          f"命中={bad_pairs[:3]}" if bad_pairs else "")

    if target:
        diff = (body_chars - target) / target * 100
        check(f"正文字数 ±15%（{body_chars}/{target}）", abs(diff) <= 15,
              f"{diff:+.1f}%（±15% 内可交付；超差先问用户是否接受）")

    print("-" * 50)
    print("样式分布: " + ", ".join(f"{k}×{v}" for k, v in styles.most_common()))

    if template and Path(template).exists():
        tz = zipfile.ZipFile(template)
        tstyles = tz.read("word/styles.xml").decode("utf-8")
        legal = set(re.findall(r'w:styleId="([^"]+)"', tstyles))
        used = set(re.findall(r'<w:pStyle w:val="([^"]+)"/>', doc_xml))
        illegal = used - legal
        check("无非法 pStyle", not illegal, f"非法={sorted(illegal)}")
        tlen, dlen = len(tstyles), len(zf.read("word/styles.xml"))
        check("样式集未膨胀", abs(dlen - tlen) < 4000, f"模板 {tlen}B 交付 {dlen}B")

    n_fail = sum(1 for _, ok, _ in STATUS if not ok)
    print("=" * 50)
    print(f"{'READY-FOR-HUMAN-REVIEW' if n_fail == 0 else 'BLOCKED'}  失败 {n_fail}/{len(STATUS)}")
    print("注：通过只代表文件内部一致，不等于 Word 渲染效果已验收。")
    return 0 if n_fail == 0 else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--template", default="")
    ap.add_argument("--target", type=int, default=0)
    ap.add_argument("--contract", default="", help="paper-project.json 路径，按它查标题配额")
    a = ap.parse_args()
    p = Path(a.path)
    if not p.exists():
        print(f"[err] 文件不存在: {p}", file=sys.stderr)
        return 2
    contract = None
    if a.contract:
        c = Path(a.contract)
        if not c.exists():
            print(f"[err] 契约不存在: {c}", file=sys.stderr)
            return 2
        try:
            contract = json.loads(c.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"[err] 契约不是合法 JSON: {e}", file=sys.stderr)
            return 2
    return verify(p, Path(a.template) if a.template else None, a.target, contract)


if __name__ == "__main__":
    sys.exit(main())
