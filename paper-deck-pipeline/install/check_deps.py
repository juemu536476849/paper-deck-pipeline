#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""依赖体检：一条命令看清「这台机器能不能跑 paper-deck-pipeline」。

用法：
    python install/check_deps.py            # 全量体检
    python install/check_deps.py --quiet    # 只报「缺」和「下一步」

退出码：0 = 必备项全齐；1 = 有必备项缺失（可选项缺失不算）。
体检**只读**，不改任何系统状态。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
VENDOR_DIR = os.path.join(HERE, "vendor")

OK, WARN, BAD = "OK", "缺", "选"


def _font_dirs():
    """字体目录候选（各平台自动探测，不写死本机路径）。"""
    home = os.path.expanduser("~")
    cands = []
    for env in ("WINDIR", "SystemRoot"):
        v = os.environ.get(env)
        if v:
            cands.append(os.path.join(v, "Fonts"))
    cands += [
        os.path.join(home, "AppData", "Local", "Microsoft", "Windows", "Fonts"),
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        "/Library/Fonts",
        "/System/Library/Fonts",
        os.path.join(home, ".fonts"),
        os.path.join(home, ".local", "share", "fonts"),
    ]
    seen, out = set(), []
    for c in cands:
        c = os.path.abspath(c)
        if c not in seen and os.path.isdir(c):
            seen.add(c)
            out.append(c)
    return out


def check_python():
    v = sys.version_info
    ok = OK if v >= (3, 8) else BAD
    return ok, "Python %d.%d.%d %s" % (v.major, v.minor, v.micro, sys.executable)


def check_pip_pkgs():
    mods = [
        ("docx", "python-docx", "S5 构建 Word（build/postprocess/verify）"),
        ("lxml", "lxml", "docx 样式重排（docx-style-retypeset）"),
        ("fitz", "PyMuPDF", "S2 抽全文 / S6 渲染 PDF 目检"),
        ("pptx", "python-pptx", "S0 读 PPT 模板页数与比例"),
    ]
    rows = []
    missing = []
    for mod, pipname, why in mods:
        try:
            __import__(mod)
            rows.append((OK, pipname, why))
        except Exception:
            rows.append((BAD, pipname, why + "　→　pip install " + pipname))
            missing.append(pipname)
    return missing, rows


def check_node():
    p = shutil.which("node")
    if not p:
        return BAD, "Node.js", "zcite_docx.py 跑 citeproc（Zotero 引注域）"
    try:
        v = subprocess.run([p, "-v"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        v = p
    return OK, "Node.js", "%s（zcite_docx.py 需要）" % v


def check_zotero():
    rows = []
    miss = []
    url = "http://127.0.0.1:23119/api/users/0/items/top?limit=1"
    try:
        req = urllib.request.Request(url, headers={"Zotero-API-Version": "3"})
        with urllib.request.urlopen(req, timeout=6) as r:
            r.read(200)
        rows.append((OK, "Zotero 本地 API", "http://127.0.0.1:23119 可达"))
    except Exception as e:
        rows.append((BAD, "Zotero 本地 API",
                     "不可达（%s）→ 先启动 Zotero；自定义库用 zotero.exe -datadir \"<ZOTERO_DATADIR>\"" % type(e).__name__))
        miss.append("Zotero 本地 API")

    datadir = os.environ.get("ZOTERO_DATADIR", "").strip()
    if not datadir:
        home = os.path.expanduser("~")
        for cand in (os.path.join(home, "Zotero"),
                     os.path.join(home, "Documents", "Zotero"),
                     os.path.join(home, "Library", "Application Support", "Zotero")):
            if os.path.isdir(cand):
                datadir = cand
                break
    if datadir and os.path.isdir(datadir):
        rows.append((OK, "Zotero 数据目录", datadir))
        styles = os.path.join(datadir, "styles")
        rows.append((OK if os.path.isdir(styles) else WARN, "Zotero styles 目录", styles))
        csl_ok = False
        if os.path.isdir(styles):
            for fn in os.listdir(styles):
                if fn.lower().endswith(".csl"):
                    csl_ok = True
                    break
        rows.append((OK if csl_ok else WARN, "已装 CSL 样式",
                     "styles/ 下有 .csl" if csl_ok else "styles/ 下没有 .csl → 按 docs/ZOTERO.md 装引注样式"))
    else:
        rows.append((WARN, "Zotero 数据目录", "没找到；设 ZOTERO_DATADIR 指向你的库目录"))
    return miss, rows


def skill_roots():
    """子 skill 可能装在这些地方，全部找一遍。"""
    home = os.path.expanduser("~")
    roots = []
    env = os.environ.get("PAPER_SKILL_ROOT", "").strip()
    if env:
        roots += [p for p in env.split(os.pathsep) if p]
    for base in (".dsh/skills", ".codex/skills", ".config/magpie/library/skills",
                 ".claude/skills", ".cline/skills", ".copilot/skills",
                 ".qoder/skills", ".zcode/skills"):
        roots.append(os.path.join(home, *base.split("/")))
    # magpie 的 skill 库：<skills>/magpie-skills/.skills/<name>
    for base in (".dsh/skills", ".codex/skills"):
        roots.append(os.path.join(home, *base.split("/"), "magpie-skills", ".skills"))
    return roots


def check_vendor():
    rows = []
    miss = []
    cats = _hub_catalogs(os.path.expanduser("~"))
    want = [
        ("zotero-word-cite", True, "S5 生成 Zotero 引注域"),
        ("docx-style-retypeset", True, "S5 样式核验 / 重排"),
        ("humanize-paper", True, "S4 写前重建论证"),
        ("clean-user-facing-text", True, "S4 洗措辞"),
        ("mcp-call-recipes", True, "MCP 参数速查"),
        ("chem-formula-format", False, "有化学式时用"),
        ("remove-ai-marks", False, "S6 交付前去 AI 痕（需要外部服务）"),
        ("ref-downloader", False, "文献补下载（需要 Edge + Python）"),
        ("ppt-master-skill", True, "S7 出 PPT（上游 MIT，需单独装）"),
        ("editable-research-ppt", False, "S7 兜底（体积大，需单独装）"),
    ]
    roots = [VENDOR_DIR] + skill_roots()
    for name, required, why in want:
        hit = None
        # ppt-master-skill 在有些机器上就叫 ppt-master
        aliases = [name] + (["ppt-master"] if name == "ppt-master-skill" else [])
        for r in roots:
            for alias in aliases:
                p = os.path.join(r, alias)
                if os.path.isfile(os.path.join(p, "SKILL.md")):
                    hit = p
                    break
            if hit:
                break
        if hit:
            rows.append((OK, name, why + "　→　" + hit))
            continue
        # 盘上没找到，再看聚合器目录：登记了且对本宿主打开，也算能用
        cat = next((c for c in cats if set(aliases) & c["skills"]), None)
        if cat:
            rows.append((OK, name, why + "　→　经 %s 聚合目录登记（宿主 %s，以工具列表为准）"
                         % (cat["label"], cat["host"])))
            continue
        rows.append((BAD if required else WARN, name, why + "　→　未找到，见 docs/SKILLS.md"))
        if required:
            miss.append(name)
    return miss, rows


def check_fonts():
    rows = []
    miss = []
    dirs = _font_dirs()
    if not dirs:
        rows.append((WARN, "中文字体", "没探测到字体目录（各平台都试过了）→ 需装 SimSun/SimHei + Times New Roman"))
        return miss, rows
    have = set()
    for d in dirs:
        try:
            for fn in os.listdir(d):
                have.add(fn.lower())
        except OSError:
            continue
    fd = dirs[0]
    for fname, label in (("simsun.ttc", "宋体 SimSun"), ("simhei.ttf", "黑体 SimHei"),
                         ("times.ttf", "Times New Roman"), ("timesbd.ttf", "Times New Roman Bold")):
        if fname in have:
            rows.append((OK, label, fd))
        else:
            rows.append((BAD, label, "缺失 → 排版会掉字，Windows「设置→字体→可选字体」装"))
            miss.append(label)
    return miss, rows


def check_optional():
    rows = []
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    rows.append((OK if soffice else WARN, "LibreOffice",
                 soffice or "没装 → 导出 PDF 改用 WPS COM / Chrome headless"))
    edge = shutil.which("msedge") or shutil.which("microsoft-edge")
    if not edge:
        local = os.environ.get("LOCALAPPDATA")
        cands = []
        if local:
            cands.append(os.path.join(local, "Microsoft", "Edge", "Application", "msedge.exe"))
        cands += [
            os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
            os.path.join(os.environ.get("ProgramFiles", ""), "Microsoft", "Edge", "Application", "msedge.exe"),
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/usr/bin/microsoft-edge",
        ]
        for c in cands:
            if c and os.path.isfile(c):
                edge = c
                break
    rows.append((OK if edge else WARN, "Microsoft Edge",
                 edge or "没装 → PMC 的人机验证页过不去，文献下载会卡"))
    url = os.environ.get("WATERMARKS_URL", "http://127.0.0.1:8765").rstrip("/")
    try:
        with urllib.request.urlopen(url + "/health", timeout=4) as r:
            r.read(120)
        rows.append((OK, "remove-ai-marks 服务", url))
    except Exception:
        rows.append((WARN, "remove-ai-marks 服务", "%s 不可达 → S6 跳过该步（如实告知，不许本地兜底）" % url))
    return rows


NEED_MCP = ["zotero", "reference", "academic", "searchlight", "playwright",
            "cas-journal", "markitdown-pdfimg"]
OPTIONAL_MCP = ["wps"]


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _config_server_names(path):
    """从宿主配置里取 server 名集合。结构化解析，不做子串匹配。"""
    low = path.lower()
    if low.endswith(".json"):
        d = _read_json(path)
        names = set()
        if isinstance(d, dict):
            for key in ("mcpServers", "servers", "mcp", "mcp_servers"):
                v = d.get(key)
                if isinstance(v, dict):
                    names |= set(v)
                elif isinstance(v, list):
                    names |= {e.get("name") for e in v
                              if isinstance(e, dict) and e.get("name")}
        return names
    if low.endswith(".toml"):
        try:
            import tomllib
            with open(path, "rb") as f:
                d = tomllib.load(f)
            sec = d.get("mcp_servers") or d.get("mcpServers") or {}
            return set(sec) if isinstance(sec, dict) else set()
        except Exception:
            return set()
    return set()


HOST_KEYS = ("dsh", "codex", "claude", "claude-desktop")


def _hub_catalogs(home):
    """宿主可能把 MCP / skill 托给聚合器管理，返回它对本宿主的视图。

    每条：{label, host, wired, mcps, skills}。聚合器**不是必需品**——
    没装就返回空列表，体检照常走直连配置。目前只认 magpie Library 这一种
    目录格式；别的聚合器要支持，就在这里加一个读取分支，调用方不用改。
    """
    out = []
    lib = _read_json(os.path.join(home, ".config", "magpie", "library.json"))
    if not (isinstance(lib, dict) and isinstance(lib.get("mcp"), list)):
        return out
    entries = {}
    for e in lib["mcp"]:
        if isinstance(e, dict) and e.get("name"):
            entries[e["name"]] = e
    sk = lib.get("skills") if isinstance(lib.get("skills"), list) else []
    applied = lib.get("applied") if isinstance(lib.get("applied"), dict) else {}
    for host in HOST_KEYS:
        info = applied.get(host)
        if not isinstance(info, dict):
            continue
        out.append({
            "label": "magpie",
            "host": host,
            "wired": set(info.get("mcp") or []),
            "mcps": {n: e for n, e in entries.items()
                     if host in (e.get("agents") or [])},
            "skills": {s["name"] for s in sk
                       if isinstance(s, dict) and s.get("name")
                       and host in (s.get("agents") or [])},
        })
    return out


def _scan_host_mcps():
    """扫宿主配置文件，返回 (found_paths, server_names)。"""
    home = os.path.expanduser("~")
    cands = [
        os.path.join(home, ".dsh", "mcp.json"),
        os.path.join(home, ".codex", "config.toml"),
        os.path.join(home, ".codex", "mcp", "mcp.json"),
        os.path.join(home, ".claude.json"),
        os.path.join(home, ".config", "magpie", "mcp.json"),
        os.path.join(home, ".config", "magpie", "mcp-hub-servers.json"),
    ]
    found = [c for c in cands if os.path.isfile(c)]
    names = set()
    for c in found:
        names |= _config_server_names(c)
    return found, names


def mcp_status():
    """给 --json / agent 用的机器可读状态。"""
    found, names = _scan_host_mcps()
    need = list(NEED_MCP)
    missing = [n for n in need if n not in names]
    if missing:  # 聚合器目录也算：宿主经 hub 用到的 server 记入
        for cat in _hub_catalogs(os.path.expanduser("~")):
            if cat["wired"] & set(need):
                names |= set(cat["mcps"]) & set(need)
        missing = [n for n in need if n not in names]
    return {
        "need": need,
        "optional": list(OPTIONAL_MCP),
        "found": len(found),
        "missing": missing,
        "ok": not missing,
        "next": [] if not missing else [
            "python install/check_deps.py --json   # 复查",
            "照 references/mcp-setup.md §3 逐个装，§4 注册并各调一次最小请求",
        ],
    }


def check_mcp_hints():
    """体检 MCP 七件套（wps 可选）对本宿主是否可用。

    主路径是直连：绝大多数人把 server 一个个写进自己的 MCP 配置里，这里结构化
    解析配置、精确比对 server 名，找到就算过。
    找不到再看聚合器目录（magpie 等）：聚合时配置里只有一个 hub，真正的 server
    存在库里、按 agents 下发给各宿主，这里读得到也算过，但不把聚合器当必需。

    注意：配置齐不等于运行时可用，最终以工具列表里的 ``<server>__<tool>``
    前缀为准（SKILL.md 铁律 11）。
    """
    rows = []
    home = os.path.expanduser("~")
    need = NEED_MCP

    found, names = _scan_host_mcps()
    missing = [n for n in need if n not in names]
    where = "、".join(os.path.basename(p) for p in found[:3]) or "无配置文件"

    if found and not missing:
        rows.append((OK, "MCP 七件套",
                     "在 %s 里全部注册（运行时以 <server>__<tool> 前缀为准）" % where))
        return rows

    # 聚合兜底：hub 在，且缺的 server 都在库里对本宿主打开，就算过
    for cat in _hub_catalogs(home):
        if not (cat["wired"] - set(need)):
            continue
        via = [n for n in missing if n in cat["mcps"]]
        if not via:
            continue
        rest = [n for n in missing if n not in via]
        detail = "宿主 %s 的 %s 经 %s 聚合目录对本宿主打开" % (
            cat["host"], "、".join(via), cat["label"])
        if rest:
            rows.append((WARN, "MCP 七件套",
                         detail + "；仍缺 %s → 在 %s 的库里给它们打开，或照 references/mcp-setup.md 装"
                         % ("、".join(rest), cat["label"])))
        else:
            rows.append((OK, "MCP 七件套", detail + "（运行时以 <server>__<tool> 前缀为准）"))
        return rows

    if not found:
        rows.append((WARN, "MCP 配置",
                     "没找到宿主 MCP 配置文件 → agent 照 references/mcp-setup.md 现装；见 docs/MCP.md"))
    else:
        rows.append((WARN, "MCP 七件套",
                     "缺 %s（结构化查于 %s）→ agent 照 references/mcp-setup.md 现场装；见 docs/MCP.md"
                     % ("、".join(missing), where)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true", help="只报缺的和下一步")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args()

    sections = []
    hard_missing = []

    ok, detail = check_python()
    sections.append(("运行时", [(ok, "Python", detail)]))
    if ok != OK:
        hard_missing.append("Python >= 3.8")

    miss, rows = check_pip_pkgs()
    sections.append(("Python 依赖", rows))
    hard_missing += miss

    ok, item, detail = check_node()
    sections.append(("Node 依赖", [(ok, item, detail)]))
    if not ok:
        hard_missing.append("Node.js")

    miss, rows = check_zotero()
    sections.append(("Zotero", rows))
    hard_missing += miss

    miss, rows = check_vendor()
    sections.append(("子 skill", rows))
    hard_missing += miss

    miss, rows = check_fonts()
    sections.append(("字体", rows))
    hard_missing += miss

    sections.append(("可选组件", check_optional()))
    sections.append(("MCP", check_mcp_hints()))

    if args.json:
        print(json.dumps({"sections": sections, "missing": hard_missing,
                          "mcp": mcp_status()}, ensure_ascii=False, indent=2))
        return 1 if hard_missing else 0

    print("=" * 72)
    print("paper-deck-pipeline 依赖体检")
    print("=" * 72)
    for name, rows in sections:
        print("\n[%s]" % name)
        for st, item, detail in rows:
            mark = {OK: "✔", BAD: "✘", WARN: "!"}[st]
            if args.quiet and st == OK:
                continue
            print("  %s %-22s %s" % (mark, item, detail))
    print("\n" + "-" * 72)
    if hard_missing:
        print("必备项缺失 %d 项：%s" % (len(hard_missing), "、".join(hard_missing)))
        print("下一步：先读 docs/INSTALL.md 装齐，再跑 python install/install.py；")
        print("        装完重跑本脚本直到全部 ✔。")
    else:
        print("必备项全部就绪。可以开工：python scripts/check_templates.py --workspace .")
    print("-" * 72)
    return 1 if hard_missing else 0


if __name__ == "__main__":
    sys.exit(main())
