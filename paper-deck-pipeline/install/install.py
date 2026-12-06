#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""paper-deck-pipeline 一键安装器（跨平台）。

做四件事：
  1) 把本 skill 装到你的 skills 目录（DSH / Codex / 任意目录）
  2) 把随包的内嵌子 skill 装到同一目录
  3) 把随包的引注样式 CSL 装进 Zotero 的 styles 目录
  4) 打印下一步该干什么

用法：
    python install/install.py                       # 自动探测 skills 目录，装全部
    python install/install.py --skills-dir ~/.codex/skills
    python install/install.py --dry-run             # 只看会做什么
    python install/install.py --no-vendor --no-csl  # 只装主 skill
    python install/install.py --csl-only            # 只装引注样式
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
PKG_DIR = os.path.dirname(SKILL_DIR)
VENDOR_DIR = os.path.join(HERE, "vendor")
CSL_SRC = os.path.join(SKILL_DIR, "assets", "styles",
                       "gbt7714-2015-bilingual-nouppercase-nourldoi.csl")
SKIP_NAMES = {"__pycache__", ".git", ".pytest_cache", "node_modules"}


def say(msg=""):
    print(msg)


def detect_skills_dir(explicit=""):
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    home = os.path.expanduser("~")
    cands = [
        os.path.join(home, ".dsh", "skills"),
        os.path.join(home, ".codex", "skills"),
        os.path.join(home, ".config", "magpie", "skills"),
    ]
    for c in cands:
        if os.path.isdir(c):
            return c
    return cands[0]


def zotero_datadir():
    d = os.environ.get("ZOTERO_DATADIR", "").strip()
    if d:
        return os.path.abspath(os.path.expanduser(d))
    home = os.path.expanduser("~")
    for cand in (os.path.join(home, "Zotero"),
                 os.path.join(home, "Documents", "Zotero"),
                 os.path.join(home, "Library", "Application Support", "Zotero")):
        if os.path.isdir(cand):
            return cand
    return os.path.join(home, "Zotero")


def copy_tree(src, dst, dry=False):
    """复制目录，跳过 __pycache__ 等；已存在的同名目录整体替换（先备份 .bak）。"""
    if dry:
        say("   [试运行] %s  →  %s" % (src, dst))
        return
    if os.path.exists(dst):
        bak = dst + ".bak"
        if os.path.exists(bak):
            shutil.rmtree(bak, ignore_errors=True)
        os.replace(dst, bak)
        say("   已存在，旧版备份到 %s" % os.path.basename(bak))
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SKIP_NAMES))


def install_skill(skills_dir, dry=False):
    dst = os.path.join(skills_dir, "paper-deck-pipeline")
    say("[1/3] 安装主 skill")
    copy_tree(SKILL_DIR, dst, dry)
    say("   → %s" % dst)


def install_vendor(skills_dir, dry=False):
    say("[2/3] 安装内嵌子 skill")
    if not os.path.isdir(VENDOR_DIR):
        say("   （没有 vendor 目录，跳过）")
        return
    for name in sorted(os.listdir(VENDOR_DIR)):
        src = os.path.join(VENDOR_DIR, name)
        if not os.path.isfile(os.path.join(src, "SKILL.md")):
            continue
        copy_tree(src, os.path.join(skills_dir, name), dry)
        say("   → %s" % name)


def install_csl(dry=False):
    say("[3/3] 安装引注样式（CSL）")
    if not os.path.isfile(CSL_SRC):
        say("   ！找不到 %s" % CSL_SRC)
        return
    dd = zotero_datadir()
    styles = os.path.join(dd, "styles")
    dst = os.path.join(styles, os.path.basename(CSL_SRC))
    if dry:
        say("   [试运行] %s  →  %s" % (CSL_SRC, dst))
        return
    os.makedirs(styles, exist_ok=True)
    if os.path.exists(dst):
        shutil.copy2(dst, dst + ".bak")
    shutil.copy2(CSL_SRC, dst)
    say("   → %s" % dst)
    say("   下一步：启动/重启 Zotero → 编辑 → 首选项 → 引用 → 样式，选「GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）」")
    say("   看不到这个样式？说明 Zotero 用的不是这个数据目录，检查 ZOTERO_DATADIR。")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", default="", help="skills 目录；默认自动探测 ~/.dsh/skills → ~/.codex/skills")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-vendor", action="store_true", help="不装内嵌子 skill")
    ap.add_argument("--no-csl", action="store_true", help="不装引注样式 CSL")
    ap.add_argument("--csl-only", action="store_true", help="只装引注样式 CSL")
    args = ap.parse_args()

    skills_dir = detect_skills_dir(args.skills_dir)

    say("=" * 68)
    say("paper-deck-pipeline 安装器")
    say("  主 skill 源：%s" % SKILL_DIR)
    say("  目标目录   ：%s" % skills_dir)
    say("=" * 68)

    if args.dry_run:
        say("\n[试运行] 不会写任何文件\n")

    if not args.csl_only:
        install_skill(skills_dir, args.dry_run)
        if not args.no_vendor:
            install_vendor(skills_dir, args.dry_run)
    if not args.no_csl:
        install_csl(args.dry_run)

    say("\n" + "-" * 68)
    say("装完了。剩下这些不是脚本能干的，按 docs/ 里的指南手工做：")
    say("  1. docs/MCP.md      —— 配 MCP 服务器（zotero / reference / academic / searchlight / playwright / cas-journal / markitdown-pdfimg 必装，wps 可选）")
    say("  2. docs/ZOTERO.md   —— 装 Zotero + 3 个必备插件（Ethereal Style / Translate / 插件市场）+ 选引注样式")
    say("  3. docs/SKILLS.md   —— 单独装 ppt-master-skill（上游 MIT，本包不内嵌）")
    say("  4. 重启你的 agent 会话，然后跑体检：")
    say("       python \"%s\"" % os.path.join(skills_dir, "paper-deck-pipeline",
                                              "install", "check_deps.py"))
    say("     全绿再开工。")
    say("-" * 68)
    return 0


if __name__ == "__main__":
    sys.exit(main())
