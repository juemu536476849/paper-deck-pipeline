#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""参考文献悬挂缩进的统一口径：固定磅值 + 编号后制表符 + 制表位。

判据与修法同源：`postprocess_paper.py` 调 `fix_document()` 修，`verify_docx.py`
调 `inspect()` 查，`fix_ref_indent.py` 是独立 CLI（可修既有 docx）。

为什么不用「悬挂缩进 2 字符」：

1. `w:hangingChars` 让 Word 按字号折算缩进，换字号、换机器口径就漂；
   同一段里出现 `w:left`（twips）与 `w:hangingChars`（字符）两种口径时，
   Word 以字符单位为准，公式里的 twips 值实际不生效。
2. 编号宽度随位数变化：五号字下半角 5.25pt，`[1] ` 占 21pt、`[10] ` 占
   26.25pt。编号后若只是空格，正文起点就跟着编号宽度左右浮动，于是
   「前十条和十条以后对不齐」。
3. 悬挂值必须 ≥ 最大编号宽度，否则首行文字越过回行缩进位置。

所以统一成：左缩进 = 悬挂缩进 = `REF_HANG_PT`，制表位落在同一位置，
`[n]` 之后是 `<w:tab/>` 而不是空格。文字一律从固定列开始，编号几位都齐。
"""
from __future__ import annotations

import copy
import re

from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

REF_STYLE_NAMES = ["参考文献", "Bibliography", "书目"]
REF_RE = re.compile(r"^[\[［]\s*(\d+)\s*[\]］]")
REF_HANG_PT = 24.0          # 0.85cm；[10] 宽 21pt，留 3pt 间隙
REF_HANG_PT_3DIGIT = 32.0   # 超过 99 条时：[100] 宽 26.25pt，24pt 不够
TOL = 0.6                   # 磅值比较容差
DEFAULT_HALF_PT = 5.25      # 五号 10.5pt 的半角宽

PPR_ORDER = [
    "pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr",
    "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs",
    "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct",
    "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
    "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
    "suppressOverlap", "jc", "textDirection", "textAlignment",
    "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr",
    "pPrChange",
]


def local(tag: str) -> str:
    return tag.split("}")[-1]


def twips(pt: float) -> int:
    return int(round(pt * 20))


def find_style(doc, names=None):
    names = names or REF_STYLE_NAMES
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


def _insert_ordered(parent, el):
    tag = local(el.tag)
    if tag not in PPR_ORDER:
        parent.append(el)
        return
    i = PPR_ORDER.index(tag)
    for child in list(parent):
        ctag = local(child.tag)
        if ctag in PPR_ORDER and PPR_ORDER.index(ctag) > i:
            child.addprevious(el)
            return
    parent.append(el)


def _get_pPr(owner_el):
    """owner_el 是 w:p 或 w:style；返回（必要时新建）w:pPr。"""
    ppr = owner_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        owner_el.insert(0, ppr)
    return ppr


def _clear_char_units(ind_el):
    """删掉 leftChars/rightChars/firstLineChars/hangingChars，只留磅值。"""
    removed = 0
    for attr in ("leftChars", "rightChars", "firstLineChars", "hangingChars"):
        key = qn("w:" + attr)
        if ind_el.get(key) is not None:
            del ind_el.attrib[key]
            removed += 1
    return removed


def _set_indent(owner_el, hang_pt: float):
    """左缩进 = 悬挂缩进 = hang_pt，清掉字符单位。"""
    ppr = _get_pPr(owner_el)
    ind = ppr.find(qn("w:ind"))
    if ind is None:
        ind = OxmlElement("w:ind")
        _insert_ordered(ppr, ind)
    _clear_char_units(ind)
    t = str(twips(hang_pt))
    ind.set(qn("w:left"), t)
    ind.set(qn("w:right"), "0")
    ind.set(qn("w:hanging"), t)
    if ind.get(qn("w:firstLine")) is not None:
        del ind.attrib[qn("w:firstLine")]
    return ppr


def _set_tab_stop(ppr, hang_pt: float):
    """制表位：左对齐，位置 = 悬挂缩进。替换掉旧的 tabs。"""
    old = ppr.find(qn("w:tabs"))
    if old is not None:
        ppr.remove(old)
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "left")
    tab.set(qn("w:pos"), str(twips(hang_pt)))
    tabs.append(tab)
    _insert_ordered(ppr, tabs)


def style_font_pt(style) -> float:
    """样式字号（磅）；取不到按五号。"""
    if style is None:
        return 10.5
    rpr = style.element.find(qn("w:rPr"))
    if rpr is not None:
        sz = rpr.find(qn("w:sz"))
        if sz is not None and sz.get(qn("w:val")):
            try:
                return float(sz.get(qn("w:val"))) / 2.0
            except ValueError:
                pass
    return 10.5


def hang_pt_for(doc) -> float:
    """按条数选档：≤99 条 27pt，否则 32pt。"""
    nos = [int(m.group(1)) for p in doc.paragraphs
           if (m := REF_RE.match(p.text))]
    return REF_HANG_PT_3DIGIT if (max(nos) if nos else 0) >= 100 else REF_HANG_PT


def _set_run_text(r_el, text: str):
    for t in r_el.findall(qn("w:t")):
        r_el.remove(t)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r_el.append(t)


def _tab_run_like(r_el):
    tab_r = OxmlElement("w:r")
    rpr = r_el.find(qn("w:rPr"))
    if rpr is not None:
        tab_r.append(copy.deepcopy(rpr))
    tab_r.append(OxmlElement("w:tab"))
    return tab_r


def tabify_entry(p) -> bool:
    """把段首 `[n]<空格>*` 改成 `[n]` + 制表符（正文整体前移亦然）。"""
    text = p.text
    m = REF_RE.match(text)
    if not m:
        return False
    if re.match(r"^[\[［]\s*\d+\s*[\]］]\t", text):
        return False  # 已经是 tab，不重复插
    end = m.end()  # 编号末尾（1-based 长度）
    orig = [r._r for r in p.runs]
    pos = 0
    idx = off = None
    for i, r in enumerate(orig):
        t = "".join(x.text or "" for x in r.findall(qn("w:t")))
        L = len(t)
        if L and pos <= end - 1 < pos + L:
            idx, off = i, end - 1 - pos
            break
        pos += L
    if idx is None:
        return False

    R = orig[idx]
    rtext = "".join(x.text or "" for x in R.findall(qn("w:t")))
    num = rtext[: off + 1]
    rest_same = rtext[off + 1:]

    _set_run_text(R, num)
    tab_r = _tab_run_like(R)
    R.addnext(tab_r)

    after = tab_r
    leftover = rest_same.lstrip(" \u3000\u00a0\t")
    if leftover:
        new_r = copy.deepcopy(R)
        _set_run_text(new_r, leftover)
        after.addnext(new_r)
        after = new_r
        rest_same = ""

    # 后续 run 的前导空白去掉（只处理到第一个有文字的 run）
    for r in orig[idx + 1:]:
        t = "".join(x.text or "" for x in r.findall(qn("w:t")))
        if not t:
            continue
        stripped = t.lstrip(" \u3000\u00a0\t")
        if stripped != t:
            _set_run_text(r, stripped)
        if stripped:
            break
    return True


def fix_document(doc, fix_entries: bool = True) -> dict:
    """修样式（可只修样式）；fix_entries=True 时顺带把 `[n]` 后的空格改成制表符。"""
    hang = hang_pt_for(doc)
    style = find_style(doc)
    if style is not None:
        ppr = _set_indent(style.element, hang)
        _set_tab_stop(ppr, hang)
    if not fix_entries:
        return {"hang_pt": hang, "tabified": 0, "style": getattr(style, "name", None)}

    n_tab = 0
    for p in doc.paragraphs:
        if not REF_RE.match(p.text):
            continue
        if style is not None and p.style is not style:
            p.style = style
        ppr = _get_pPr(p._p)
        ind = ppr.find(qn("w:ind"))
        if ind is not None:
            _clear_char_units(ind)
        _set_tab_stop(ppr, hang)
        if tabify_entry(p):
            n_tab += 1
    return {"hang_pt": hang, "tabified": n_tab, "style": getattr(style, "name", None)}


def inspect(doc) -> list[str]:
    """返回问题列表；空列表 = 对齐口径合规（文档没有 [n] 条目时不适用，视作通过）。"""
    entries = [p for p in doc.paragraphs if REF_RE.match(p.text)]
    if not entries:
        return []
    issues: list[str] = []
    style = find_style(doc)
    if style is None:
        return ["找不到「参考文献」段落样式（模板需内置）"]

    ppr = style.element.find(qn("w:pPr"))
    ind = ppr.find(qn("w:ind")) if ppr is not None else None
    if ind is None:
        issues.append("样式「参考文献」没有缩进设置")
    else:
        chars = [a for a in ("leftChars", "rightChars", "firstLineChars", "hangingChars")
                 if ind.get(qn("w:" + a)) is not None]
        if chars:
            issues.append(f"样式仍用字符单位（{','.join(chars)}），Word 会按字号折算")
        try:
            left = float(ind.get(qn("w:left")) or 0) / 20.0
            hanging = float(ind.get(qn("w:hanging")) or 0) / 20.0
            first = float(ind.get(qn("w:firstLine")) or 0) / 20.0
        except ValueError:
            left = hanging = first = -1
        if abs(left - hanging) > TOL:
            issues.append(f"左缩进 {left:.2f}pt ≠ 悬挂 {hanging:.2f}pt（首行不在 0 或回行错位）")
        if first and abs(first) > TOL:
            issues.append(f"样式带 firstLine={first:.2f}pt，会叠在悬挂上")
        tabs = ppr.findall(qn("w:tabs") + "/" + qn("w:tab"))
        positions = [float(t.get(qn("w:pos")) or 0) / 20.0 for t in tabs]
        if not any(abs(x - hanging) <= TOL for x in positions):
            issues.append(f"样式制表位 {positions} 未落在悬挂位置 {hanging:.1f}pt")

    hang = hang_pt_for(doc)
    half = style_font_pt(style) / 2.0 or DEFAULT_HALF_PT
    max_no = max(int(REF_RE.match(p.text).group(1)) for p in entries)
    need = len(f"[{max_no}]") * half + 2.0
    if ind is not None and hanging + TOL < need:
        issues.append(f"最大编号 {max_no} 需 {need:.1f}pt，悬挂只有 {hanging:.1f}pt，"
                      f"建议提到 {REF_HANG_PT_3DIGIT:.0f}pt")

    no_tab = []
    bad_direct = []
    for p in entries:
        if not re.match(r"^[\[\uff3b]\s*\d+\s*[\]\uff3d]\t", p.text):
            no_tab.append(p.text[:24])
        ppr_p = p._p.find(qn("w:pPr"))
        pind = ppr_p.find(qn("w:ind")) if ppr_p is not None else None
        if pind is not None:
            chars = [a for a in ("leftChars", "hangingChars") if pind.get(qn("w:" + a)) is not None]
            if chars:
                bad_direct.append(p.text[:24])
    if no_tab:
        issues.append(f"{len(no_tab)} 条编号后不是制表符（正文起点随编号宽度漂）例: {no_tab[:2]}")
    if bad_direct:
        issues.append(f"{len(bad_direct)} 条条目带字符单位直接缩进 例: {bad_direct[:2]}")
    return issues
