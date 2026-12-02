#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""S0 用：扫出可用的论文母版与 PPT 模板，避免「用户以为给了、其实没给」。

用法：
    python check_templates.py --workspace "<课程目录>/<项目目录>"
    python check_templates.py --workspace . --root "<课程目录>"
    python check_templates.py --workspace . --root-env PAPER_COURSE_ROOT

输出三段：
  [论文母版]  候选 .docx（名字含 模版/模板/template），标注是否在 --root 根目录
  [PPT 模板]  候选 .pptx（名字含 模板/模版/template），标注页数与 16:9
  [结论]      给 S0 问卷用的建议值，可直接抄进确认单
退出码恒为 0；找不到不算错，交给问卷去问。
"""
import argparse
import os
import sys

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


DOC_HINTS = ("模版", "模板", "template", "Template")
SKIP_DIRS = {
    "99_归档", "__pycache__", ".git", "node_modules", "_tmp", "_render",
    "backups", "versions", "_retypeset", "制作工程", "写作过程", "_work", "build",
}
OUT_DIRS = {"07_课程论文", "09_PPT", "05_tools", "build", "deliverables"}


def walk(base, exts, top_only=False):
    if top_only:
        try:
            names = os.listdir(base)
        except OSError:
            return
        for fn in names:
            p = os.path.join(base, fn)
            if os.path.isfile(p) and fn.lower().endswith(exts) and not fn.startswith("~$"):
                yield p
        return
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.startswith("~$"):
                continue
            low = fn.lower()
            if not low.endswith(exts):
                continue
            yield os.path.join(dirpath, fn)


def is_template_name(path):
    name = os.path.basename(path)
    if any(k in name for k in ("备份", "backup", "副本", "旧模板", "样式调整前", "行距", "段距")):
        return False
    return any(h.lower() in name.lower() for h in DOC_HINTS)


def pptx_info(path):
    try:
        from pptx import Presentation
        from pptx.util import Emu
    except Exception:
        return (None, None)
    try:
        p = Presentation(path)
        w, h = p.slide_width, p.slide_height
        ratio = "16:9" if w and h and abs(w / h - 16 / 9) < 0.06 else ("4:3" if w and h and abs(w / h - 4 / 3) < 0.06 else "%.2f:1" % (w / h))
        return (len(p.slides), ratio)
    except Exception:
        return (None, None)


def detect_root(ws):
    """从 workspace 向上找课程根目录：优先含 模版*.docx 的祖先，其次名字含「课程/教学/teaching/course」的祖先。"""
    cur = ws
    fallback = ""
    for _ in range(6):
        try:
            names = os.listdir(cur)
        except OSError:
            names = []
        if any(n.lower().endswith(".docx") and is_template_name(os.path.join(cur, n)) for n in names):
            return cur
        base = os.path.basename(cur)
        if not fallback and any(k in base for k in ("课程", "教学", "teaching", "course")):
            fallback = cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return fallback or ws


def rel(path, base):
    try:
        return os.path.relpath(path, base)
    except Exception:
        return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=".", help="项目工作区，默认当前目录（不许问用户）")
    ap.add_argument("--root", default="", help="课程根目录；默认从 workspace 向上自动找（含 模版*.docx 或名字含「课程/教学」的祖先）")
    ap.add_argument("--root-env", default="PAPER_COURSE_ROOT",
                    help="从该环境变量读课程根目录（存在时优先于自动探测）；默认 PAPER_COURSE_ROOT")
    args = ap.parse_args()

    ws = os.path.abspath(args.workspace)
    env_root = os.environ.get(args.root_env, "").strip()
    if args.root:
        root = os.path.abspath(args.root)
    elif env_root:
        root = os.path.abspath(env_root)
    else:
        root = detect_root(ws)

    docs, decks = [], []
    # 1) 项目工作区里递归找（用户自己放进来的模板）
    for p in walk(ws, (".docx",)):
        if is_template_name(p):
            docs.append((p, ws, False))
    for p in walk(ws, (".pptx",)):
        if is_template_name(p):
            decks.append((p, ws, os.path.basename(os.path.dirname(p)) in OUT_DIRS))
    # 2) 课程根目录：只看根目录一层 + 本课程文件夹
    if os.path.isdir(root):
        for p in walk(root, (".docx",), top_only=True):
            if is_template_name(p):
                docs.append((p, root, True))
        for p in walk(root, (".pptx",), top_only=True):
            if is_template_name(p):
                decks.append((p, root, False))
        try:
            rel_ws = os.path.relpath(ws, root).replace("\\", "/")
        except Exception:
            rel_ws = ""
        course = "" if rel_ws.startswith("..") else rel_ws.split("/")[0]
        if course and course != ".":
            cdir = os.path.join(root, course)
            if os.path.isdir(cdir):
                for p in walk(cdir, (".docx",), top_only=True):
                    if is_template_name(p):
                        docs.append((p, root, False))
                for p in walk(cdir, (".pptx",), top_only=True):
                    if is_template_name(p):
                        decks.append((p, root, False))

    # 去重（同一绝对路径只留一次）
    seen, docs_u = set(), []
    for p, base, at_root in docs:
        if p in seen:
            continue
        seen.add(p)
        docs_u.append((p, base, at_root))
    seen, decks_u = set(), []
    for p, base, outdir in decks:
        if p in seen:
            continue
        seen.add(p)
        decks_u.append((p, base, outdir))

    print("[论文母版]（.docx，名字含 模版/模板/template）")
    if not docs_u:
        print("  （无）")
    for p, base, at_root in sorted(docs_u, key=lambda x: (not x[2], -os.path.getsize(x[0]))):
        tag = []
        if at_root:
            tag.append("在课程根目录")
        if "模版_宋体" in os.path.basename(p) or "宋体" in os.path.basename(p):
            tag.append("已宋体化副本")
        print("  %-60s %6.1f KB  %s" % (rel(p, base), os.path.getsize(p) / 1024, " ".join(tag)))

    print("\n[PPT 模板]（.pptx，名字含 模板/模版/template）")
    if not decks_u:
        print("  （无）")
    for p, base, outdir in sorted(decks_u, key=lambda x: -os.path.getsize(x[0])):
        n, ratio = pptx_info(p)
        extra = []
        if n:
            extra.append("%d 页" % n)
        if ratio:
            extra.append(ratio)
        if outdir:
            extra.append("注意：看起来是已交付件，不像模板")
        print("  %-60s %6.1f KB  %s" % (rel(p, base), os.path.getsize(p) / 1024, " ".join(extra)))

    print("\n[结论]")
    root_doc = ""
    try:
        for n in sorted(os.listdir(root)):
            if n.lower().endswith(".docx") and is_template_name(os.path.join(root, n)):
                root_doc = os.path.join(root, n)
                break
    except OSError:
        pass
    if root_doc:
        print("  论文母版建议：%s（课程根目录默认母版，存在）" % root_doc)
    elif docs_u:
        # 优先用原始母版，别把「模版_宋体.docx」这种派生物当源
        orig = [d for d in docs_u if "宋体" not in os.path.basename(d[0])]
        best = (orig or docs_u)[0]
        print("  论文母版建议：%s（根目录无 模版.docx，用这个并让用户确认）" % best[0])
    else:
        print("  论文母版建议：未找到 → 问用户要模板路径，或先按内置字号规范出一版")
    if decks_u:
        best = sorted(decks_u, key=lambda x: (x[2], -os.path.getsize(x[0])))[0]
        print("  PPT 模板建议：%s（在工作区里已找到，让用户确认是不是这一份）" % best[0])
    else:
        print("  PPT 模板建议：工作区未发现模板 → 请用户把 .pptx 放进工作区根目录后再开工")
    return 0


if __name__ == "__main__":
    sys.exit(main())
