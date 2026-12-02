#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回读 .docx，按 w:vertAlign 还原出 <sub>/<sup> 标记，用于验证排版结果。"""
import sys

from docx import Document
from docx.oxml.ns import qn


def run_markup(run) -> str:
    rpr = run._r.find(qn("w:rPr"))
    style = ""
    if rpr is not None:
        va = rpr.find(qn("w:vertAlign"))
        if va is not None:
            style = va.get(qn("w:val")) or ""
    text = run.text
    if style == "subscript":
        return f"<sub>{text}</sub>"
    if style == "superscript":
        return f"<sup>{text}</sup>"
    return text


def dump(doc):
    for p in doc.paragraphs:
        if p.text.strip():
            print("".join(run_markup(r) for r in p.runs))
    for t in doc.tables:
        for row in t.rows:
            cells = ["".join(run_markup(r) for r in c.paragraphs[0].runs) for c in row.cells]
            if any(c.strip() for c in cells):
                print(" | ".join(cells))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    dump(Document(sys.argv[1]))
