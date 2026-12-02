#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF -> 带页码锚点的纯文本。

用法:
    python extract_pdf.py 01_pdfs/03_xxx.pdf -o 02_markdown/03_xxx.txt
    python extract_pdf.py 01_pdfs/*.pdf -o 02_markdown/ --batch

输出格式:
    === [p.1] ===
    ...正文...
"""
import argparse
import sys
from pathlib import Path

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass



def extract_one(pdf: Path, out: Path) -> int:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        print("[err] 需要 PyMuPDF: pip install pymupdf", file=sys.stderr)
        return 1

    doc = fitz.open(str(pdf))
    lines = []
    for i, page in enumerate(doc, 1):
        lines.append(f"=== [p.{i}] ===")
        txt = page.get_text("text")
        lines.append(txt.rstrip())
        lines.append("")
    doc.close()

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    chars = sum(len(x) for x in lines)
    print(f"[ok] {pdf.name} -> {out}  pages={len(lines)//3} chars={chars}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--batch", action="store_true", help="多个 PDF 时按名字写入目录")
    a = ap.parse_args()

    out = Path(a.out)
    rc = 0
    if a.batch:
        if not out.is_dir():
            print("[err] --batch 时 -o 必须是已存在的目录", file=sys.stderr)
            return 2
        for p in a.inputs:
            src = Path(p)
            rc |= extract_one(src, out / (src.stem + ".txt"))
    else:
        if len(a.inputs) != 1:
            print("[err] 单个输出时只能给一个 PDF", file=sys.stderr)
            return 2
        rc = extract_one(Path(a.inputs[0]), out)
    return rc


if __name__ == "__main__":
    sys.exit(main())
