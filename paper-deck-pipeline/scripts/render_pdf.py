#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 PDF 每页渲染成 PNG，供目检版式与字体。

用法:
    python render_pdf.py 07_课程论文/课程论文_定稿.pdf -o _tmp/render --dpi 110
    python render_pdf.py 定稿.pdf -o _tmp/render --clip 60,80,540,140 --prefix zoom

输出: <prefix>_p01.png ... 另打印每页文本块字体统计（-f）。
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--clip", default="", help="裁剪区 x0,y0,x1,y1（磅）")
    ap.add_argument("--pages", default="", help="如 1-3,7")
    ap.add_argument("--prefix", default="page")
    ap.add_argument("-f", "--fonts", action="store_true", help="统计字体/字号")
    a = ap.parse_args()

    try:
        import fitz
    except ImportError:
        print("[err] 需要 PyMuPDF: pip install pymupdf", file=sys.stderr)
        return 2

    src = Path(a.pdf)
    if not src.exists():
        print(f"[err] 文件不存在: {src}", file=sys.stderr)
        return 2

    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(src))
    want = set()
    if a.pages:
        for part in a.pages.split(","):
            if "-" in part:
                s, e = part.split("-")
                want |= set(range(int(s), int(e) + 1))
            elif part.strip():
                want.add(int(part))

    clip = None
    if a.clip:
        clip = fitz.Rect(*[float(x) for x in a.clip.split(",")])

    font_stat = Counter()
    for i, page in enumerate(doc, 1):
        if want and i not in want:
            continue
        pix = page.get_pixmap(dpi=a.dpi, clip=clip)
        dst = outdir / f"{a.prefix}_p{i:02d}.png"
        pix.save(str(dst))
        print(f"[ok] {dst}  {pix.width}x{pix.height}")
        if a.fonts:
            d = page.get_text("dict")
            for blk in d.get("blocks", []):
                for line in blk.get("lines", []):
                    for span in line.get("spans", []):
                        if span.get("text", "").strip():
                            font_stat[(span["font"], round(span["size"], 1))] += len(span["text"])

    if a.fonts:
        print("-" * 50)
        print("字体/字号分布（按字符数）:")
        for (font, size), n in font_stat.most_common(15):
            print(f"  {font:32s} {size:5.1f}pt  {n} 字符")
        # SimSun 就是宋体的英文名，TimesNewRoman* 是西文正常形态；
        # 其余（SimHei 黑体、FangSong 仿宋、Calibri、Arial、KaiTi 等）才算可疑，
        # 说明样式集没生效、或某段被手工设过字体。
        def expected(name):
            n = name.replace("-", "").replace(" ", "").lower()
            return n.startswith("simsun") or n.startswith("timesnewroman") or n.startswith("times")

        bad = sorted({f"{f}({s}pt)" for (f, s) in font_stat if not expected(f)})
        if bad:
            print(f"[warn] 出现意外字体（应只有宋体 SimSun + Times New Roman）: {bad}")
    doc.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
