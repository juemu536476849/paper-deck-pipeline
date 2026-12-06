#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zotero 域插入后的样式后处理：抹掉直接字符格式，接回母版样式。

必须放在 zcite 之后、verify 之前跑。zcite 会给「参考文献」标题和条目
写入 rFonts/b/sz 这类直接格式，条目也不会自动挂上「参考文献」段落样式。
最后统一修一次参考文献悬挂缩进：左缩进=悬挂=22pt、制表位同位置、
编号后 `<w:tab/>`（`ref_indent.py` 是判据源，verify 查同一套口径）。

用法:
    python postprocess_paper.py 课程论文_zotero.docx -o 课程论文_样式版.docx
"""
import argparse
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref_indent as ri  # noqa: E402

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


KEEP_RPR = {qn("w:rStyle"), qn("w:vertAlign")}
REF_STYLE_NAMES = ["参考文献", "Bibliography", "书目"]
LABEL_STYLE_NAMES = ["加粗标签", "BoldLabel"]
H1_NAMES = ["Heading 1", "标题 1"]


def local(tag):
    return tag.split("}")[-1]


def find_style(doc, names):
    for n in names:
        try:
            return doc.styles[n]
        except KeyError:
            pass
    low = {n.lower() for n in names}
    for st in doc.styles:
        if (st.name or "").lower() in low or (getattr(st, "style_id", "") or "").lower() in low:
            return st
    return None


def strip_rpr(run_el):
    rpr = run_el.find(qn("w:rPr"))
    if rpr is None:
        return 0
    n = 0
    for child in list(rpr):
        if child.tag not in KEEP_RPR:
            rpr.remove(child)
            n += 1
    if len(rpr) == 0:
        run_el.remove(rpr)
    return n


def strip_ppr_rpr(p_el):
    ppr = p_el.find(qn("w:pPr"))
    if ppr is not None:
        rpr = ppr.find(qn("w:rPr"))
        if rpr is not None:
            ppr.remove(rpr)


def ensure_label(doc):
    st = find_style(doc, LABEL_STYLE_NAMES)
    if st is None:
        st = doc.styles.add_style("加粗标签", WD_STYLE_TYPE.CHARACTER)
        st.font.bold = True
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    src = Path(a.input)
    if not src.exists():
        print(f"[err] 文件不存在: {src}", file=sys.stderr)
        return 2

    doc = Document(str(src))
    ref_style = find_style(doc, REF_STYLE_NAMES)
    h1 = find_style(doc, H1_NAMES)
    ensure_label(doc)

    n_strip = n_removed = n_ref = 0
    in_ref = False

    for p in list(doc.paragraphs):
        p_el = p._p
        text = p.text.strip()
        has_br = any(local(c.tag) == "br" for c in p_el.iter())

        # 纯换行空段直接删（zcite 常在文献表前插一个分页空段）
        if not text and has_br:
            p_el.getparent().remove(p_el)
            n_removed += 1
            continue

        if text == "参考文献" and (p.style.name or "").startswith("Heading"):
            in_ref = True
            if h1 is not None:
                p.style = h1
            p.paragraph_format.page_break_before = False
            for r in p.runs:
                n_strip += strip_rpr(r._r)
            strip_ppr_rpr(p_el)
            continue

        if in_ref and text:
            if ref_style is not None:
                p.style = ref_style
            for r in p.runs:
                n_strip += strip_rpr(r._r)
            strip_ppr_rpr(p_el)
            n_ref += 1
            continue

        for r in p.runs:
            n_strip += strip_rpr(r._r)
        strip_ppr_rpr(p_el)

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    ref_stat = ri.fix_document(doc)
    doc.save(str(out))
    print(f"[ok] {out}")
    print(f"     清理直接格式 {n_strip} 处，删空段 {n_removed} 个，文献条目 {n_ref} 条")
    print(f"     参考文献悬挂缩进 {ref_stat['hang_pt']:.1f}pt，编号后补制表符 {ref_stat['tabified']} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
