# -*- coding: utf-8 -*-
"""检查执行清单（qa/checklist.md）是否按契约全部走完。

用法:
    python check_checklist.py --project .
    python check_checklist.py --project . --checklist qa/checklist.md

判据:
    - 契约推导出的必做行都在；
    - 必做行没有 未开始 / 进行中；
    - 跳过的行写了理由；
    - 完成的行证据非空，写了路径的证据文件存在。
退出码: 0 全部通过；1 有失败项；2 文件缺失。
"""
import argparse
import json
import re
import sys
from pathlib import Path

ALWAYS = ["C01", "C02", "C03", "C04", "C05", "C06", "C18"]
PAPER = ["C07", "C08", "C10", "C11", "C12", "C13", "C14", "C15", "C16", "C17"]
FIG = ["C09"]
PPT = ["C19"]

ROW = re.compile(r"^\|\s*(C\d{2})\s*\|")


def required_ids(contract):
    req = contract.get("requirements") or {}
    tmpl = contract.get("templates") or {}
    dels = contract.get("deliverables") or []
    ids = list(ALWAYS)
    wants_paper = (
        "paper" in dels
        or tmpl.get("docx")
        or req.get("minChars") is not None
        or req.get("maxChars") is not None
    )
    if wants_paper:
        ids += PAPER
        if req.get("requireFigures", False):
            ids += FIG
    if "ppt" in dels or tmpl.get("pptxSlides") is not None or tmpl.get("pptx"):
        ids += PPT
    return ids


def parse_rows(text):
    rows = {}
    dup = []
    for line in text.splitlines():
        m = ROW.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rid = cells[0]
        if rid in rows:
            dup.append(rid)
        rows[rid] = cells
    return rows, dup


def status_of(cell):
    if "✅" in cell:
        return "done"
    if "⏭" in cell:
        return "skip"
    if "🔄" in cell:
        return "doing"
    return "pending"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=".")
    ap.add_argument("--checklist", default="qa/checklist.md")
    ap.add_argument("--contract", default="paper-project.json")
    a = ap.parse_args()

    project = Path(a.project).resolve()
    checklist = project / a.checklist
    contract_p = project / a.contract
    if not checklist.exists():
        print(f"[err] 找不到执行清单: {checklist}", file=sys.stderr)
        return 2
    if not contract_p.exists():
        print(f"[err] 找不到契约: {contract_p}", file=sys.stderr)
        return 2

    contract = json.loads(contract_p.read_text(encoding="utf-8"))
    required = required_ids(contract)
    rows, dup = parse_rows(checklist.read_text(encoding="utf-8"))

    errors, warnings = [], []
    if dup:
        errors.append(f"重复编号: {sorted(set(dup))}")

    missing = [i for i in required if i not in rows]
    if missing:
        errors.append(f"缺少必做行: {missing}（不许删行，条件不满足改 ⏭ 并写理由）")

    done = skipped = 0
    for rid, cells in rows.items():
        if len(cells) < 8:
            errors.append(f"{rid} 列数不足（需要 8 列）")
            continue
        ev = cells[7]
        st = status_of(cells[6])
        is_req = rid in required
        if st == "done":
            done += 1
            if ev in ("", "-", "—", "无"):
                errors.append(f"{rid} 标完成但没有证据")
            elif re.search(r"[\\/]", ev) and not ev.startswith("http"):
                p = project / ev.split()[0]
                if not p.exists():
                    errors.append(f"{rid} 证据路径不存在: {ev}")
        elif st == "skip":
            skipped += 1
            if ev in ("", "-", "—"):
                errors.append(f"{rid} 跳过但没有写理由")
        elif is_req and st in ("pending", "doing"):
            errors.append(f"{rid} 未完成（{cells[6]}）")
        elif st == "pending" and not is_req:
            warnings.append(f"{rid} 未做但不在本次必做范围（建议标 ⏭ 并写理由）")

    print(f"必做 {len(required)} 项，清单 {len(rows)} 行，完成 {done}，跳过 {skipped}")
    for e in errors:
        print(f"[FAIL] {e}")
    for w in warnings[:5]:
        print(f"[WARN] {w}")
    if errors:
        print("CHECKLIST: FAIL")
        return 1
    print("CHECKLIST: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
