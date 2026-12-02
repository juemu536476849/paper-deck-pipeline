#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""chemformat.py — 化学式上下标自动排版

把 Word (.docx) 或纯文本里的化学式排版成论文规范：
    CO2      -> CO<sub>2</sub>
    NO3-     -> NO<sub>3</sub><sup>-</sup>
    Fe3+     -> Fe<sup>3+</sup>
    SO42-    -> SO<sub>4</sub><sup>2-</sup>
    CuSO4·5H2O -> CuSO<sub>4</sub>·5H<sub>2</sub>O

docx 模式直接改 w:vertAlign（Word 的"下标/上标"字符格式），不是插入 Unicode 小字符，
所以字体、行距、复制粘贴、转 PDF 都和正常 Word 排版一致。

用法：
    python chemformat.py in.docx                 # 生成 in_chem.docx
    python chemformat.py in.docx -o out.docx
    python chemformat.py in.docx --check         # 只报告，不写文件
    python chemformat.py --text "CO2 and NO3-"   # 文本预览
"""
from __future__ import annotations

import argparse
import copy
import re
import sys
from typing import List, Tuple

Segment = Tuple[str, str]  # (text, style) style: "" | "sub" | "sup"

# ---------------------------------------------------------------- Unicode 映射
SUB_MAP = {
    "₀": "0", "₁": "1", "₂": "2", "₃": "3", "₄": "4",
    "₅": "5", "₆": "6", "₇": "7", "₈": "8", "₉": "9",
    "₊": "+", "₋": "-", "₌": "=", "₍": "(", "₎": ")",
    "ₐ": "a", "ₑ": "e", "ₒ": "o", "ₓ": "x", "ₕ": "h",
    "ₖ": "k", "ₗ": "l", "ₘ": "m", "ₙ": "n", "ₚ": "p",
    "ₛ": "s", "ₜ": "t",
}
SUP_MAP = {
    "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
    "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
    "⁺": "+", "⁻": "\u2212", "⁼": "=", "⁽": "(", "⁾": ")",
    "ⁿ": "n",
}

MINUS = "\u2212"  # 上标里用真正的减号，比 hyphen 好看

# 电荷符号后面允许出现的边界（不能紧跟字母）
CHARGE_RE = re.compile(r"(\d*)([+\-\u2212])")

# 单原子离子把末尾计量数当电荷时，允许的最大电荷数（避免 C60+ 被吃成 C^60+）
MAX_MAGNITUDE = 9


def _is_element_start(ch: str) -> bool:
    return ch.isupper()


def parse_formula(s: str, i: int):
    """从 s[i] 开始尝试解析一个化学式。

    返回 (end_index, segments) 或 None。
    segments 已经带上 sub / sup 标记。
    """
    n = len(s)
    toks: List[Segment] = []
    j = i
    depth = 0
    elems = 0
    has_group = False

    while j < n:
        c = s[j]

        if c.isupper():                      # 元素符号 + 可选计量数
            start = j
            j += 1
            if j < n and s[j].islower():
                j += 1
            toks.append((s[start:j], ""))
            elems += 1
            if j < n and s[j].isdigit():
                start = j
                while j < n and s[j].isdigit():
                    j += 1
                if j + 1 < n and s[j] == "." and s[j + 1].isdigit():   # Ru0.3
                    j += 1
                    while j < n and s[j].isdigit():
                        j += 1
                toks.append((s[start:j], "sub"))

        elif c == "(":
            depth += 1
            has_group = True
            toks.append((c, ""))
            j += 1

        elif c == ")":
            if depth == 0:
                break
            depth -= 1
            toks.append((c, ""))
            j += 1
            if j < n and s[j].isdigit():
                start = j
                while j < n and s[j].isdigit():
                    j += 1
                toks.append((s[start:j], "sub"))

        elif c in "·•":
            # 结晶水：CuSO4·5H2O —— 系数 5 是正体，不算下标
            k = j + 1
            coef = ""
            if k < n and s[k].isdigit():
                start = k
                while k < n and s[k].isdigit():
                    k += 1
                coef = s[start:k]
            if k < n and s[k].isupper():
                toks.append((c, ""))
                if coef:
                    toks.append((coef, ""))
                j = k
            else:
                break                        # 是自由基点 O2•-，交给电荷逻辑

        else:
            break

    if depth != 0 or elems == 0:
        return None

    # ---- 电荷 ----
    m = CHARGE_RE.match(s, j)
    if m:
        digits, sign = m.group(1), m.group(2)
        end = m.end()
        if str(sign) in "-\u2212":
            sign = MINUS
        # 单原子离子：Fe3+ / Cl- / O2- —— 末尾计量数其实是电荷数
        if digits == "" and not has_group and elems == 1 and toks and toks[-1][1] == "sub":
            mag = toks[-1][0]
            if mag.isdigit() and int(mag) <= MAX_MAGNITUDE:
                toks.pop()
                digits = mag
        # 多原子离子：SO42- / CO32- / Fe(CN)63- —— 最后一个数字是电荷数
        elif digits == "" and toks and toks[-1][1] == "sub":
            mag = toks[-1][0]
            if len(mag) >= 2 and mag[-1].isdigit() and int(mag[-1]) <= MAX_MAGNITUDE:
                rest, last = mag[:-1], mag[-1]
                toks[-1] = (rest, "sub") if rest else None  # type: ignore[assignment]
                if toks[-1] is None:
                    toks.pop()
                digits = last
        toks.append((digits + sign, "sup"))
    else:
        end = j

    return end, toks


def format_plain(s: str) -> List[Segment]:
    """把一段纯文本切成 (文本, 样式) 片段。"""
    out: List[Segment] = []
    i = 0
    n = len(s)
    last = 0
    while i < n:
        c = s[i]
        if _is_element_start(c) and (i == 0 or not s[i - 1].isalpha()):
            res = parse_formula(s, i)
            if res:
                end, toks = res
                if end >= n or not s[end].isalpha():   # 公式后面不能再接字母
                    if last < i:
                        out.append((s[last:i], ""))
                    out.extend([t for t in toks if t and t[0]])
                    i = end
                    last = end
                    continue
        i += 1
    if last < n:
        out.append((s[last:], ""))
    return [seg for seg in out if seg[0]]


def format_text(s: str) -> List[Segment]:
    """纯文本入口：先把已有的 Unicode 上下标统一成真上下标，再解析化学式。"""
    out: List[Segment] = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c in SUB_MAP or c in SUP_MAP:
            kind = "sub" if c in SUB_MAP else "sup"
            table = SUB_MAP if kind == "sub" else SUP_MAP
            j = i
            buf = []
            while j < n and s[j] in table:
                buf.append(table[s[j]])
                j += 1
            out.append(("".join(buf), kind))
            i = j
            continue
        # 收集一段普通文本
        j = i
        while j < n and s[j] not in SUB_MAP and s[j] not in SUP_MAP:
            j += 1
        out.extend(format_plain(s[i:j]))
        i = j
    return [seg for seg in out if seg[0]]


def to_markup(segs: List[Segment]) -> str:
    """预览用：<sub>/<sup> 标注。"""
    out = []
    for text, style in segs:
        if style == "sub":
            out.append(f"<sub>{text}</sub>")
        elif style == "sup":
            out.append(f"<sup>{text}</sup>")
        else:
            out.append(text)
    return "".join(out)


# ---------------------------------------------------------------- docx 处理
VERTALIGN_AFTER = {"w:rtl", "w:cs", "w:em", "w:lang",
                   "w:eastAsianLayout", "w:specVanish", "w:oMath"}


def _set_vertalign(rpr, style: str):
    """在 w:rPr 上设置/清除 vertAlign，保持 OOXML schema 顺序。"""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    for va in rpr.findall(qn("w:vertAlign")):
        rpr.remove(va)
    if style not in ("sub", "sup"):
        return
    va = OxmlElement("w:vertAlign")
    va.set(qn("w:val"), "subscript" if style == "sub" else "superscript")
    insert_at = len(rpr)
    for idx, child in enumerate(rpr):
        tag = child.tag
        for name in VERTALIGN_AFTER:
            if tag == qn(name):
                insert_at = idx
                break
        if insert_at != len(rpr):
            break
    rpr.insert(insert_at, va)


def _replace_run(run_el, segs: List[Segment]):
    """把一个 run 拆成多个 run，按样式设置 vertAlign。"""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    parent = run_el.getparent()
    idx = list(parent).index(run_el)

    for k, (text, style) in enumerate(segs):
        new = copy.deepcopy(run_el)
        for child in list(new):
            if child.tag in (qn("w:t"), qn("w:br"), qn("w:tab"), qn("w:cr")):
                new.remove(child)
        rpr = new.find(qn("w:rPr"))
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            new.insert(0, rpr)
        _set_vertalign(rpr, style)
        t = OxmlElement("w:t")
        t.set(qn("xml:space"), "preserve")
        t.text = text
        new.append(t)
        parent.insert(idx + k, new)

    parent.remove(run_el)


def _iter_paragraphs(doc):
    def from_story(story):
        for p in story.paragraphs:
            yield p
        for tbl in story.tables:
            yield from from_table(tbl)

    def from_table(tbl):
        for row in tbl.rows:
            for cell in row.cells:
                yield from from_story(cell)

    yield from from_story(doc)
    for section in doc.sections:
        for part in (section.header, section.footer,
                     section.first_page_header, section.first_page_footer,
                     section.even_page_header, section.even_page_footer):
            try:
                yield from from_story(part)
            except Exception:
                continue


def process_docx(src: str, dst: str, check_only: bool = False):
    from docx import Document
    from docx.oxml.ns import qn

    doc = Document(src)
    total = 0
    risky = 0

    for para in _iter_paragraphs(doc):
        for run in list(para.runs):
            el = run._r
            if el.find(qn("w:drawing")) is not None:      # 图片、图表
                continue
            if el.find(qn("w:fldChar")) is not None:      # 域代码
                continue
            text = run.text
            if not text or len(text) < 2:
                continue
            segs = format_text(text)
            if len(segs) == 1 and segs[0][1] == "":        # 无需改动
                continue
            changed = to_markup(segs)
            if changed != text:
                total += 1
                if any(s[1] == "sup" for s in segs):
                    risky += 1
                print(f"  {text!r}\n    -> {changed}")
                if not check_only:
                    _replace_run(el, segs)

    if check_only:
        print(f"\n[check] {total} 处 run 需要排版")
    else:
        doc.save(dst)
        print(f"\n[saved] {dst}  改动 {total} 处 run（其中 {risky} 处含电荷上标）")
    return total


# ---------------------------------------------------------------- CLI
def main(argv=None):
    # Windows 控制台默认 GBK，打印 − / ₂ 会炸，强制 UTF-8
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="化学式上下标自动排版")
    ap.add_argument("input", nargs="?", help="输入 .docx")
    ap.add_argument("-o", "--output", help="输出 .docx（默认 <input>_chem.docx）")
    ap.add_argument("--check", action="store_true", help="只报告，不写文件")
    ap.add_argument("--text", help="纯文本预览，例如 --text \"CO2, NO3-\"")
    args = ap.parse_args(argv)

    if args.text:
        segs = format_text(args.text)
        print(args.text)
        print(to_markup(segs))
        return 0

    if not args.input:
        ap.print_help()
        return 2

    out = args.output
    if not out and not args.check:
        out = re.sub(r"\.docx$", "", args.input, flags=re.I) + "_chem.docx"

    print(f"[in] {args.input}")
    process_docx(args.input, out, check_only=args.check)
    return 0


if __name__ == "__main__":
    sys.exit(main())
