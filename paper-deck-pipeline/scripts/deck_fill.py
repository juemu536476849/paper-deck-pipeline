#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 ppt-master 的 round-trip 工作区里批量填页：复制骨架页、换文字、换配色、出 page_plan.json。

它只做「机械替换」，不代替 ppt-master 的 lint / quality_checker / svg_to_pptx 三道门。
用法:

    python deck_fill.py --workspace 09_PPT/svg --spec deck.json

deck.json:
{
  "palette": {"#AF5819": "#1F4E79"},
  "pages": [
    {"out": "p01_封面.svg", "from": 1, "texts": {"2": ["光反应电子传递", "的调控节点"], "3": "副标题"}},
    {"out": "p02_目录.svg", "from": 2, "texts": {"4": "第一章"}}
  ]
}

`texts` 的键是页面内 <text> 元素的**序号**（从 1 开始，按文档顺序）。
值给字符串=单行；给列表=多行，自动写成 ppt-master 的 lines 模型。
"""
import argparse
import json
import re
import sys
from pathlib import Path

# Windows 控制台默认不是 UTF-8，中文输出会乱码；统一在这里钉死。
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # 老 Python / 非标准流
    pass


TEXT_RE = re.compile(r"<text ([^>]*)>(.*?)</text>", re.S)


def build_lines(lines):
    """按 ppt-master 的 text-model=lines 约定拼内层。"""
    if not lines:
        return ""
    first = f"<tspan><tspan>{lines[0]}</tspan></tspan>"
    rest = "".join(
        f'<tspan data-paragraph-line-break="1">{ln}</tspan>' for ln in lines[1:]
    )
    return first + rest


def fill(svg_text, mapping):
    matches = list(TEXT_RE.finditer(svg_text))
    if not matches:
        return svg_text, []
    out, last, missed = [], 0, []
    for idx, m in enumerate(matches, 1):
        if str(idx) not in mapping:
            continue
        attrs, inner = m.group(1), m.group(2)
        val = mapping[str(idx)]
        if isinstance(val, list):
            if "data-pptx-text-model" in attrs:
                new_inner = build_lines(val)
            else:
                # 单行槽位塞了多行：退化成第一行，避免破坏定位
                new_inner = val[0]
                missed.append((idx, "多行塞进单行槽位，只取第一行"))
        else:
            new_inner = val
            if "data-paragraph-line-break" in inner:
                new_inner = build_lines([val])
        out.append(svg_text[last:m.start()])
        out.append(f"<text {attrs}>{new_inner}</text>")
        last = m.end()
    out.append(svg_text[last:])
    for k in mapping:
        if int(k) > len(matches):
            missed.append((k, f"该页只有 {len(matches)} 个 text 元素"))
    return "".join(out), missed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    ap.add_argument("--spec", required=True)
    a = ap.parse_args()

    ws = Path(a.workspace).resolve()
    flat = ws / "authoring-svg-flat"
    if not flat.is_dir():
        print(f"[err] 找不到 {flat}", file=sys.stderr)
        return 2

    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    palette = {k.upper(): v for k, v in (spec.get("palette") or {}).items()}
    plan = {"schema": "ppt-master.roundtrip-page-plan.v1", "pages": []}
    problems = []

    for page in spec["pages"]:
        src = flat / f"slide_{int(page['from']):02d}.svg"
        if not src.exists():
            problems.append(f"[err] 缺源页 {src.name}")
            continue
        txt = src.read_text(encoding="utf-8")
        txt, missed = fill(txt, page.get("texts") or {})
        for k, why in missed:
            problems.append(f"[warn] {page['out']} text[{k}]: {why}")
        for old, new in palette.items():
            txt = re.sub(old, new, txt, flags=re.I)
        dst = flat / page["out"]
        dst.write_text(txt, encoding="utf-8")
        entry = {"source_slide": int(page["from"])}
        if page["out"] != f"slide_{int(page['from']):02d}.svg":
            entry["svg"] = page["out"]
        plan["pages"].append(entry)
        print(f"[ok] {src.name} → {dst.name}  替换 {len(page.get('texts') or {})} 处")

    (ws / "page_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[ok] page_plan.json：{len(plan['pages'])} 页")
    for p in problems:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
