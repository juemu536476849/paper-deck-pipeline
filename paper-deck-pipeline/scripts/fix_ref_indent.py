#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修既有 docx 的参考文献悬挂缩进：固定磅值 + 编号后制表符 + 制表位。

不改文字、不改样式集，只动「参考文献」样式的 w:ind / w:tabs，和每个 `[n]`
条目里编号与正文之间的那一个空格。判据见 ref_indent.py。

用法:
    python fix_ref_indent.py 论文.docx                    # 就地修
    python fix_ref_indent.py 论文.docx -o 论文_修正.docx   # 另存
    python fix_ref_indent.py 论文.docx --check            # 只查不改，退出码 0/1
"""
import argparse
import sys
from pathlib import Path

from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref_indent as ri  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("-o", "--out", default="")
    ap.add_argument("--check", action="store_true", help="只检查，不改文件")
    ap.add_argument("--style-only", action="store_true",
                    help="只修「参考文献」样式（模板没有条目时用）")
    a = ap.parse_args()

    src = Path(a.path)
    if not src.exists():
        print(f"[err] 文件不存在: {src}", file=sys.stderr)
        return 2

    doc = Document(str(src))

    if a.check:
        issues = ri.inspect(doc)
        for i in issues:
            print(f"[FAIL] {i}")
        print("[OK] 参考文献悬挂对齐" if not issues else f"共 {len(issues)} 项问题")
        return 0 if not issues else 1

    stat = ri.fix_document(doc, fix_entries=not a.style_only)
    out = Path(a.out) if a.out else src
    doc.save(str(out))
    print(f"[ok] {out}")
    print(f"     悬挂/左缩进 = {stat['hang_pt']:.1f}pt；编号后补制表符 {stat['tabified']} 条；"
          f"样式 = {stat['style']}")
    if a.style_only:
        return 0
    left = ri.inspect(Document(str(out)))
    real = [i for i in left if "没有识别到" not in i]
    if real:
        print("[warn] 修后仍有问题：")
        for i in real:
            print(f"       - {i}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
