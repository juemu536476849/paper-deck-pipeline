#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""标题体检：题名与各级小标题是否简短、学术化、书面语。

用法:
    python check_headings.py 07_课程论文/课程论文_源稿.md
    python check_headings.py 03_研究设计/课程论文大纲.md
    python check_headings.py 07_课程论文/课程论文_样式版.docx
    python check_headings.py 大纲.md 源稿.md --strict

判据与字数上限全部来自同目录的 heading_rules.py，
与 lint_language.py、verify_docx.py 共用一套数字，不在这里另写。

退出码: 0 = 无 ERROR（--strict 时 WARN 也算 1）；1 = 有 ERROR；2 = 文件读不了
"""
import argparse
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，中文会乱码
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heading_rules as hr  # noqa: E402


def md_headings(path: Path):
    """[(行号, 层级键, 标题文字)]；跳过 ``` 代码块。"""
    out = []
    fence = False
    for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = raw.strip()
        if s.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if s.startswith("#"):
            hashes = len(s) - len(s.lstrip("#"))
            if hashes > 4:
                continue
            lvl = {1: "title", 2: "h1", 3: "h2", 4: "h3"}[hashes]
            out.append((i, lvl, s[hashes:].strip()))
    return out


def docx_headings(path: Path):
    """[(段落序号, 层级键, 标题文字)]，按 Word 样式判层级。"""
    from docx import Document

    out = []
    for i, p in enumerate(Document(str(path)).paragraphs, 1):
        name = p.style.name if p.style is not None else ""
        lvl = hr.level_of_style(name)
        if lvl and p.text.strip():
            out.append((i, lvl, p.text.strip()))
    return out


def check_file(path: Path, strict: bool) -> int:
    if not path.exists():
        print(f"[err] 文件不存在: {path}", file=sys.stderr)
        return 2
    if path.suffix.lower() == ".docx":
        items = docx_headings(path)
    elif path.suffix.lower() in (".md", ".markdown"):
        items = md_headings(path)
    else:
        print(f"[err] 只认 .md / .docx: {path}", file=sys.stderr)
        return 2

    print(f"== {path}")
    n_err = n_warn = 0
    if not items:
        print("[WARN] 没有找到任何标题：确认源稿里用了 # / ## / ###，或 docx 套了标题样式")
        return 0 if not strict else 1

    for ln, lvl, text in items:
        issues = hr.analyze(text, lvl)
        n = hr.count_units(text)
        label = hr.LEVEL_NAMES.get(lvl, "标题")
        hard = hr.LIMITS.get(lvl, (15, 20))[1]
        head = f"L{ln} {label}「{text}」{n} 字（上限 {hard}）"
        if not issues:
            print(f"[OK]    {head}")
            continue
        for it in issues:
            print(f"[{it['level']}] {head}")
            print(f"        -> {it['name']}：{it['advice']}")
            if it["level"] == "ERROR":
                n_err += 1
            else:
                n_warn += 1

    print("-" * 50)
    print(f"标题 {len(items)} 条  ERROR {n_err}  WARN {n_warn}")
    if n_err:
        return 1
    if strict and n_warn:
        return 1
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--strict", action="store_true", help="WARN 也返回非零")
    a = ap.parse_args()
    rc = 0
    for p in a.paths:
        rc = max(rc, check_file(Path(p), a.strict))
    return rc


if __name__ == "__main__":
    sys.exit(main())
