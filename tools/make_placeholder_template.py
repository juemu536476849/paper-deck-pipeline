#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成开源包的占位论文母版 assets/模版_占位.docx。

这不是任何课程的真实母版，只是把流水线依赖的样式集摆好，让构建链能跑通。
真实交付前请让用户换成自己的母版（见 docs/INSTALL.md「论文母版」一节）。

样式取值口径见 paper-deck-pipeline/references/docx.md 的「实测参考值」表。
"""
import os
import re
import sys
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                   "paper-deck-pipeline", "assets", "模版_占位.docx")

TNR = "Times New Roman"
SONG = "宋体"


def _fonts(rPr, ascii_font=TNR, ea=SONG):
    rf = rPr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rPr.insert(0, rf)
    rf.set(qn("w:ascii"), ascii_font)
    rf.set(qn("w:hAnsi"), ascii_font)
    rf.set(qn("w:cs"), ascii_font)
    rf.set(qn("w:eastAsia"), ea)


def _pPr(style):
    return style.element.get_or_add_pPr()


def set_spacing(pPr, before, after, line, rule="auto"):
    sp = pPr.find(qn("w:spacing"))
    if sp is None:
        sp = OxmlElement("w:spacing")
        pPr.append(sp)
    sp.set(qn("w:before"), str(before))
    sp.set(qn("w:after"), str(after))
    sp.set(qn("w:line"), str(line))
    sp.set(qn("w:lineRule"), rule)


def set_ind(pPr, first=None, left=None, hanging=None, hanging_chars=None):
    ind = pPr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        pPr.append(ind)
    if first is not None:
        ind.set(qn("w:firstLine"), str(first))
    if left is not None:
        ind.set(qn("w:left"), str(left))
    if hanging is not None:
        ind.set(qn("w:hanging"), str(hanging))
    if hanging_chars is not None:
        ind.set(qn("w:hangingChars"), str(hanging_chars))


def set_jc(pPr, val="both"):
    jc = pPr.find(qn("w:jc"))
    if jc is None:
        jc = OxmlElement("w:jc")
        pPr.append(jc)
    jc.set(qn("w:val"), val)


def set_flag(pPr, tag):
    if pPr.find(qn("w:" + tag)) is None:
        pPr.append(OxmlElement("w:" + tag))


def style_font(style, size_pt, bold=False, ea=SONG):
    f = style.font
    f.name = TNR
    f.size = Pt(size_pt)
    f.bold = bold
    rPr = style.element.get_or_add_rPr()
    _fonts(rPr, TNR, ea)
    szCs = rPr.find(qn("w:szCs"))
    if szCs is None:
        szCs = OxmlElement("w:szCs")
        rPr.append(szCs)
    szCs.set(qn("w:val"), str(int(size_pt * 2)))


def strip_styles_with_effects(path):
    """去掉 Word 2010 的 stylesWithEffects 部件。

    它带着一套与 styles.xml 平行的样式，会让流水线「样式集未膨胀」「样式零直接格式」
    的校验误判为 FAIL。真实课程母版一般没有这个部件，交付链也是按「没有」设计的，
    所以占位母版也要跟真实母版对齐。
    """
    src = zipfile.ZipFile(path, "r")
    if "word/stylesWithEffects.xml" not in src.namelist():
        src.close()
        return False
    tmp = path + ".tmp"
    out = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
    for item in src.infolist():
        if item.filename == "word/stylesWithEffects.xml":
            continue
        data = src.read(item.filename)
        if item.filename == "[Content_Types].xml":
            s = data.decode("utf-8")
            s = re.sub(r'<Override PartName="/word/stylesWithEffects\.xml"[^>]*/>', "", s)
            data = s.encode("utf-8")
        elif item.filename == "word/_rels/document.xml.rels":
            s = data.decode("utf-8")
            s = re.sub(r'<Relationship[^>]*Target="stylesWithEffects\.xml"[^>]*/>', "", s)
            data = s.encode("utf-8")
        out.writestr(item, data)
    out.close()
    src.close()
    os.replace(tmp, path)
    return True


def main():
    doc = Document()

    # ---- 页面设置：A4，上下 2.30cm，左右 2.50cm ----
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.30)
    sec.bottom_margin = Cm(2.30)
    sec.left_margin = Cm(2.50)
    sec.right_margin = Cm(2.50)

    styles = doc.styles

    # ---- Normal ----
    normal = styles["Normal"]
    style_font(normal, 12)
    pPr = _pPr(normal)
    set_spacing(pPr, 120, 120, 288, "auto")
    set_ind(pPr, first=480)
    set_jc(pPr, "both")

    # ---- Heading 1 / 2 ----
    h1 = styles["Heading 1"]
    style_font(h1, 16, bold=True)
    pPr = _pPr(h1)
    set_spacing(pPr, 210, 210, 288, "auto")
    set_ind(pPr, first=480)
    set_jc(pPr, "left")
    set_flag(pPr, "keepNext")
    set_flag(pPr, "keepLines")

    h2 = styles["Heading 2"]
    style_font(h2, 12, bold=False)
    pPr = _pPr(h2)
    set_spacing(pPr, 120, 120, 288, "auto")
    set_ind(pPr, first=480)
    set_jc(pPr, "left")
    set_flag(pPr, "keepNext")

    # ---- Caption ----
    cap = styles["Caption"]
    style_font(cap, 10)
    pPr = _pPr(cap)
    set_spacing(pPr, 0, 0, 240, "auto")
    set_ind(pPr, first=0)
    set_jc(pPr, "center")

    # ---- Title ----
    title = styles["Title"]
    style_font(title, 19, bold=True)
    pPr = _pPr(title)
    set_spacing(pPr, 0, 120, 240, "auto")
    set_ind(pPr, first=0)
    set_jc(pPr, "center")

    # ---- 自定义段落样式「参考文献」 ----
    from docx.enum.style import WD_STYLE_TYPE
    try:
        ref = styles["参考文献"]
    except KeyError:
        ref = styles.add_style("参考文献", WD_STYLE_TYPE.PARAGRAPH)
    ref.base_style = styles["Normal"]
    style_font(ref, 10.5)
    pPr = _pPr(ref)
    set_spacing(pPr, 0, 60, 360, "auto")
    set_ind(pPr, left=480, hanging=480, hanging_chars=200)
    set_jc(pPr, "left")

    # ---- 自定义字符样式「加粗标签」(styleId=BoldLabel) ----
    try:
        bl = styles["加粗标签"]
    except KeyError:
        bl = styles.add_style("加粗标签", WD_STYLE_TYPE.CHARACTER)
    bl.element.set(qn("w:styleId"), "BoldLabel")
    bl.font.bold = True

    # ---- 正文内容：给用户看的一页说明 ----
    doc.add_paragraph("论文母版占位样例", style="Title")
    doc.add_paragraph(
        "这是 paper-deck-pipeline 开源包自带的占位母版，不是任何课程的真实母版。",
        style="Normal")
    doc.add_paragraph(
        "它只用来验证「Markdown → Word」构建链能跑通，并给出流水线依赖的样式集："
        "Normal / Heading 1 / Heading 2 / Caption / Title / 参考文献 / 加粗标签。",
        style="Normal")
    doc.add_paragraph("一、如何换成自己的母版", style="Heading 1")
    doc.add_paragraph(
        "把你的课程母版 .docx 放进工作区根目录，或设置环境变量 PAPER_TEMPLATE_DOCX 指向它，"
        "再跑 scripts/check_templates.py 确认被识别到即可。不要改这个占位文件。", style="Normal")
    doc.add_paragraph("二、样式速查", style="Heading 1")
    doc.add_paragraph(
        "正文 Normal：Times New Roman + 宋体 12 pt，首行缩进 2 字符，行距 1.2，两端对齐。", style="Normal")
    doc.add_paragraph(
        "标题 Heading 1：16 pt 加粗；Heading 2：12 pt。全文统一宋体 + Times New Roman 黑色。",
        style="Normal")
    doc.add_paragraph(
        "参考文献 样式：10.5 pt，悬挂缩进 2 字符，行距 1.5。", style="Normal")
    doc.add_paragraph(
        "图注 Caption：10 pt，居中，文字不超过 15 字。", style="Normal")
    doc.add_paragraph("图 1 占位图注示例", style="Caption")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    stripped = strip_styles_with_effects(OUT)
    print("已生成:", os.path.normpath(OUT))
    print("大小: %.1f KB" % (os.path.getsize(OUT) / 1024))
    print("已去掉 stylesWithEffects 部件:", stripped)
    return 0


if __name__ == "__main__":
    sys.exit(main())
