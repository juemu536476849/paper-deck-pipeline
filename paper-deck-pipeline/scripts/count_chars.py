#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统计正文汉字数（排除标题/摘要/图注/参考文献）。

用法:
    python count_chars.py 07_课程论文/课程论文_样式版.docx
    python count_chars.py 07_课程论文/源稿.md --md

判据: len(re.findall(r"[\u4e00-\u9fff]", text))
"""
import argparse
import re
import sys
from pathlib import Path

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


CJK = re.compile(r"[\u4e00-\u9fff]")
CAP_RE = re.compile(r"^图\s*\d+")
REF_HEAD_RE = re.compile(r"^#{1,3}\s*参考文献\s*$")


def count_md(path: Path):
    text = path.read_text(encoding="utf-8")
    keep, in_ref = [], False
    for line in text.splitlines():
        s = line.strip()
        if REF_HEAD_RE.match(s):
            in_ref = True
            continue
        if in_ref:
            continue
        if not s:
            keep.append("")
            continue
        if s.startswith("#"):
            continue
        if CAP_RE.match(s):
            continue
        if s.startswith("!["):
            continue
        if s.startswith("**摘要**") or s.startswith("**关键词**"):
            continue
        keep.append(s)
    body = "\n".join(keep)
    return len(CJK.findall(body)), body


def count_docx(path: Path):
    from docx import Document

    doc = Document(str(path))
    skip = {"Title", "Heading 1", "Heading 2", "Heading 3", "Caption", "参考文献",
            "标题", "标题 1", "标题 2", "标题 3", "题注"}
    keep, in_ref = [], False
    total_all = 0
    for p in doc.paragraphs:
        name = p.style.name if p.style is not None else ""
        text = p.text.strip()
        if not text:
            continue
        total_all += len(CJK.findall(text))
        if text == "参考文献" and name.startswith("Heading"):
            in_ref = True
            continue
        if in_ref:
            continue
        if name in skip:
            continue
        if CAP_RE.match(text):
            continue
        keep.append(text)
    body = "\n".join(keep)
    return len(CJK.findall(body)), body, total_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--target", type=int, default=0, help="目标字数，用于算偏差")
    ap.add_argument("--show", action="store_true", help="打印正文预览")
    a = ap.parse_args()

    p = Path(a.path)
    if not p.exists():
        print(f"[err] 文件不存在: {p}", file=sys.stderr)
        return 2

    if a.md or p.suffix.lower() in (".md", ".markdown"):
        n, body = count_md(p)
        print(f"正文汉字数: {n}")
    else:
        n, body, total = count_docx(p)
        print(f"正文汉字数: {n}   (全文含标题摘要共 {total})")

    if a.target:
        diff = (n - a.target) / a.target * 100
        flag = "OK" if abs(diff) <= 15 else "超差"
        print(f"目标 {a.target}  偏差 {diff:+.1f}%  [{flag}]（阈值 ±15%，与 verify_docx 一致）")
    if a.show:
        print("-" * 40)
        print(body[:2000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
