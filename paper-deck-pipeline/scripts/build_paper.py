#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""md -> docx：只用样式，不写直接字符格式。

用法:
    python build_paper.py --md 源稿.md --template 模版.docx --out raw.docx \
        [--fig-dir 08_论文插图] [--fig-width 14] [--fig-map fig_widths.json]

约定:
    # 标题            -> Title
    姓名 学号          -> Normal 居中
    **摘要** 正文      -> Normal + BoldLabel 标签 + 空格
    **关键词** a b c   -> 同上
    ## 一级标题        -> Heading 1
    ### 二级标题       -> Heading 2
    ![图1 xxx](a.png)  -> 居中图片段
    图1 xxx[@KEY]      -> Caption 居中
    其余               -> Normal
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


EA_FONT = "宋体"
LATIN_FONT = "Times New Roman"

STYLE_ALIASES = {
    "title": ["Title", "标题", "论文标题"],
    "h1": ["Heading 1", "标题 1", "一级标题"],
    "h2": ["Heading 2", "标题 2", "二级标题"],
    "h3": ["Heading 3", "标题 3", "三级标题"],
    "caption": ["Caption", "题注", "图注"],
    "normal": ["Normal", "正文"],
    "ref": ["参考文献", "Bibliography"],
    "label": ["加粗标签", "BoldLabel"],
}

IMG_RE = re.compile(r"^!\[(?P<alt>.+)\]\((?P<path>[^()]+)\)\s*$")
CAP_RE = re.compile(r"^图\s*\d+")
NAME_RE = re.compile(r"^姓名\s+\S*(?:\s+\d{6,})?\s*$")
LABEL_RE = re.compile(r"^\*\*(摘要|关键词)\*\*\s*[:：]?\s*")
REF_HEAD_RE = re.compile(r"^#{1,3}\s*参考文献\s*$")


def find_style(doc, key):
    """按名称/别名/styleId 找样式。"""
    names = STYLE_ALIASES.get(key, [key])
    for n in names:
        try:
            return doc.styles[n]
        except KeyError:
            pass
    lowered = {n.lower().replace(" ", "") for n in names}
    for st in doc.styles:
        sid = (getattr(st, "style_id", "") or "").lower()
        nm = (st.name or "").lower().replace(" ", "")
        if sid in lowered or nm in lowered:
            return st
    return None


def set_style_fonts(style, latin=LATIN_FONT, ea=EA_FONT):
    rpr = style.element.get_or_add_rPr()
    rf = rpr.get_or_add_rFonts()
    rf.set(qn("w:ascii"), latin)
    rf.set(qn("w:hAnsi"), latin)
    rf.set(qn("w:eastAsia"), ea)
    rf.set(qn("w:cs"), latin)


def ensure_label_style(doc):
    st = find_style(doc, "label")
    if st is None:
        st = doc.styles.add_style("加粗标签", WD_STYLE_TYPE.CHARACTER)
        st.font.bold = True
        st.font.size = None
    return st


def patch_template(src: Path, dst: Path) -> Path:
    """复制母版，把标题/图注字体改成宋体+TNR，并确保有 BoldLabel 字符样式。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    doc = Document(str(dst))
    for key in ("title", "h1", "h2", "h3", "caption", "normal", "ref"):
        st = find_style(doc, key)
        if st is not None:
            try:
                set_style_fonts(st)
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] 改字体失败 {key}: {exc}", file=sys.stderr)
    ensure_label_style(doc)
    doc.save(str(dst))
    return dst


def clear_body(doc):
    body = doc.element.body
    for child in list(body):
        if child.tag == qn("w:sectPr"):
            continue
        body.remove(child)


def word_count_runs(runs):
    return sum(len(r.text or "") for r in runs)


def add_text_runs(p, text, bold_style=None):
    """把 **加粗** 拆成 BoldLabel 运行；其余为普通 run。"""
    parts = re.split(r"(\*\*.+?\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            r = p.add_run(part[2:-2])
            if bold_style is not None:
                r.style = bold_style
        else:
            p.add_run(part)


def para_zero_indent(p):
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.left_indent = Pt(0)


def build(md_path: Path, template: Path, out_path: Path, fig_dir: Path,
          fig_width: float, fig_map: dict):
    if template and template.exists():
        # 宋体化副本放在母版旁边（即 05_tools/），不要跟着输出文件走，
        # 否则输出目录里会再长出一层 05_tools/。
        # 例外：母版来自 skill 自带 assets/（只读区），副本落到输出目录，别污染 skill。
        if template.parent.name == "assets":
            patched = out_path.parent / "模版_宋体.docx"
        else:
            patched = template.parent / "模版_宋体.docx"
        try:
            patch_template(template, patched)
            doc = Document(str(patched))
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] 母版处理失败，改用空文档: {exc}", file=sys.stderr)
            doc = Document()
    else:
        doc = Document()
        for key in ("title", "h1", "h2", "caption", "normal"):
            st = find_style(doc, key)
            if st is not None:
                set_style_fonts(st)

    styles = {k: find_style(doc, k) for k in
              ("title", "h1", "h2", "h3", "caption", "normal", "label")}
    if styles["label"] is None:
        styles["label"] = ensure_label_style(doc)

    clear_body(doc)

    text = md_path.read_text(encoding="utf-8")
    raw_blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
    # 图片与图注常写成相邻两行（中间没有空行），拆成两个块再各自处理
    blocks = []
    for b in raw_blocks:
        ls = b.splitlines()
        if len(ls) >= 2 and IMG_RE.match(ls[0].strip()) and CAP_RE.match(ls[1].strip()):
            blocks.append(ls[0].strip())
            blocks.append("\n".join(ls[1:]).strip())
        else:
            blocks.append(b)

    n_img = n_cap = n_para = 0
    for block in blocks:
        m = IMG_RE.match(block)
        if m:
            p = doc.add_paragraph(style=styles["normal"])
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para_zero_indent(p)
            pf = p.paragraph_format
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)
            pf.keep_with_next = True
            img = Path(m.group("path"))
            if not img.is_absolute():
                img = (md_path.parent / img).resolve()
            if not img.exists() and fig_dir:
                img = (fig_dir / Path(m.group("path")).name).resolve()
            if img.exists():
                w = fig_map.get(img.name, fig_width)
                p.add_run().add_picture(str(img), width=Cm(float(w)))
                n_img += 1
            else:
                p.add_run(f"[缺图: {m.group('path')}]")
            continue

        if CAP_RE.match(block.splitlines()[0]):
            p = doc.add_paragraph(style=styles["caption"] or styles["normal"])
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para_zero_indent(p)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            add_text_runs(p, " ".join(block.split()))
            n_cap += 1
            continue

        if REF_HEAD_RE.match(block):
            p = doc.add_paragraph(style=styles["h1"] or styles["normal"])
            p.add_run("参考文献")
            continue

        first = block.splitlines()[0]
        if block.startswith("# ") and not block.startswith("## "):
            p = doc.add_paragraph(style=styles["title"] or styles["normal"])
            add_text_runs(p, first[2:].strip())
            continue
        if block.startswith("### "):
            p = doc.add_paragraph(style=styles["h2"] or styles["h1"] or styles["normal"])
            add_text_runs(p, first[4:].strip())
            continue
        if block.startswith("## "):
            p = doc.add_paragraph(style=styles["h1"] or styles["normal"])
            add_text_runs(p, first[3:].strip())
            continue

        if NAME_RE.match(first):
            p = doc.add_paragraph(style=styles["normal"])
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para_zero_indent(p)
            p.add_run(first.strip())
            continue

        m = LABEL_RE.match(block)
        if m:
            label = m.group(1)
            rest = block[m.end():].strip()
            p = doc.add_paragraph(style=styles["normal"])
            r = p.add_run(label)
            r.style = styles["label"]
            p.add_run("　" + rest)
            n_para += 1
            continue

        p = doc.add_paragraph(style=styles["normal"])
        add_text_runs(p, " ".join(block.split()), bold_style=styles["label"])
        n_para += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"[ok] {out_path}  段落={n_para} 图={n_img} 图注={n_cap}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", required=True)
    ap.add_argument("--template", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fig-dir", default="")
    ap.add_argument("--fig-width", type=float, default=14.0)
    ap.add_argument("--fig-map", default="")
    a = ap.parse_args()

    fig_map = {}
    if a.fig_map and Path(a.fig_map).exists():
        fig_map = json.loads(Path(a.fig_map).read_text(encoding="utf-8"))

    build(
        Path(a.md).resolve(),
        Path(a.template).resolve() if a.template else None,
        Path(a.out).resolve(),
        Path(a.fig_dir).resolve() if a.fig_dir else None,
        a.fig_width,
        fig_map,
    )


if __name__ == "__main__":
    main()
