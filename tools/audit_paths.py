#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""开源包体检：扫出所有「固定路径 / 本机痕迹」。

用法：
    python tools/audit_paths.py            # 扫包根目录
    python tools/audit_paths.py <目录>     # 扫指定目录

规则分两层：
- 通用规则写在 BASE_RULES 里，可以公开（盘符、UNC、家目录、会话指纹）；
- 本机专有规则（用户名、私密目录名、机构名、代理端口）**不许**写进本文件，
  放在不入库的 tools/audit_paths.local.txt 里，一行一个正则，# 开头为注释；
  也可用环境变量 AUDIT_EXTRA_PATTERNS 传入，多条用分号分隔。
  两者都不存在时只跑通用规则。

本文件会被自己扫描（不再跳过自身），所以里面不许出现任何本机字面量。

规则：文本文件逐行匹配；.docx/.xpi/.zip 等二进制按 zip 内的文本部件扫。
白名单只对「命中的那一小段」生效，不对整行生效。
"""
from __future__ import annotations

import os
import re
import sys
import zipfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 通用规则：命中即可公开，不针对某台机器
BASE_RULES = [
    ("Windows 盘符路径", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^ \"'`\n]*"), "写死的盘符路径"),
    ("UNC 路径", re.compile(r"(?<![A-Za-z0-9])\\\\[A-Za-z0-9][A-Za-z0-9_.-]{1,20}\\[A-Za-z0-9_$][A-Za-z0-9_.$-]*"), "写死的网络路径"),
    ("Unix 家目录", re.compile(r"(?<![A-Za-z0-9])/(?:home|Users|root|opt|mnt)/[A-Za-z0-9_.-]+/?"), "写死的 Linux/mac 路径"),
    ("会话指纹", re.compile(r"(?<![0-9a-f])(?=[0-9a-f]{16,}(?![0-9a-f]))(?=[0-9a-f]*[a-f])[0-9a-f]{16,}(?![0-9a-f])"), "疑似会话 id / 哈希"),
]

# 本机专有规则文件名：不入库，由本机自己维护
LOCAL_RULES_FILE = "audit_paths.local.txt"


def load_local_rules() -> list:
    """读本机专有规则：tools/audit_paths.local.txt，外加环境变量 AUDIT_EXTRA_PATTERNS。"""
    pats = []
    here = os.path.dirname(os.path.abspath(__file__))
    local = os.path.join(here, LOCAL_RULES_FILE)
    if os.path.isfile(local):
        with open(local, encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    pats.append(line)
    pats += [p.strip() for p in os.environ.get("AUDIT_EXTRA_PATTERNS", "").split(";") if p.strip()]

    out = []
    for p in pats:
        try:
            out.append(("本机专有", re.compile(p), "本机规则（%s）" % LOCAL_RULES_FILE))
        except re.error as e:
            print("  ! 跳过无法编译的本机规则 %r：%s" % (p, e), file=sys.stderr)
    return out


RULES = BASE_RULES + load_local_rules()

# 这些部件里的命中是字体签名 / 主题哈希，不是路径也不是会话 id
PART_IGNORE = {
    "会话指纹": ("fonttable.xml", "theme1.xml", "themeoverrides.xml"),
}

# 白名单：命中片段本身即可接受
WHITELIST = [
    (re.compile(r"127\.0\.0\.1:23119"), "Zotero 本地 API 固定端口"),
    (re.compile(r"127\.0\.0\.1:8765"), "remove-ai-marks 本地服务默认端口"),
    (re.compile(r"^https?://"), "公网地址"),
]

TEXT_EXT = {".md", ".py", ".txt", ".json", ".csl", ".sh", ".ps1", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".html"}
BIN_EXT = {".docx", ".xpi", ".zip", ".pptx", ".xlsx"}


def wl_of(frag: str) -> str:
    for rx, why in WHITELIST:
        if rx.search(frag):
            return why
    return ""


def scan_text(name: str, text: str, out: list):
    low = name.lower()
    for i, line in enumerate(text.splitlines(), 1):
        for rule, rx, why in RULES:
            if any(tag in low for tag in PART_IGNORE.get(rule, ())):
                continue
            for m in rx.finditer(line):
                frag = m.group(0).strip()
                out.append((name, i, rule, frag[:70], wl_of(frag), why))


def scan_file(path: str, root: str, out: list):
    rel = os.path.relpath(path, root).replace("\\", "/")
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in BIN_EXT and zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if not n.endswith((".xml", ".txt", ".json", ".md", ".rels")):
                        continue
                    try:
                        data = z.read(n).decode("utf-8", errors="ignore")
                    except Exception:
                        continue
                    scan_text("%s!%s" % (rel, n), data, out)
        elif ext in TEXT_EXT or ext in ("", ".gitignore"):
            with open(path, encoding="utf-8", errors="ignore") as f:
                scan_text(rel, f.read(), out)
    except Exception as e:
        out.append((rel, 0, "读取失败", str(e)[:70], "", ""))


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else
                           os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    out = []
    n_files = 0
    for r, ds, fs in os.walk(root):
        ds[:] = [d for d in ds if d not in (".git", "__pycache__", "node_modules")]
        for f in fs:
            if f.endswith(".pyc"):
                continue
            if f == LOCAL_RULES_FILE:
                continue  # 本机规则文件本身不扫，它就是要放这些字面量的地方
            n_files += 1
            scan_file(os.path.join(r, f), root, out)

    hard = [x for x in out if not x[4]]
    soft = [x for x in out if x[4]]
    print("扫描 %d 个文件，命中 %d 处（可接受 %d / 待处理 %d）" % (n_files, len(out), len(soft), len(hard)))
    print("=" * 72)
    if hard:
        print("【待处理：固定路径 / 本机痕迹】")
        for name, ln, rule, frag, _, why in hard:
            print("  %s:%s  [%s] %s" % (name, ln, rule, frag))
    else:
        print("【待处理】无")
    if soft:
        print("\n【可接受（白名单，去重）】")
        seen = set()
        for name, ln, rule, frag, why, _ in soft:
            key = (rule, why, frag)
            if key in seen:
                continue
            seen.add(key)
            print("  [%s] %s  —— %s" % (rule, frag, why))
    print("=" * 72)
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
