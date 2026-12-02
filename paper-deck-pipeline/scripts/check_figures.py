#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图片与图注核查：图号连续唯一 / 正文引用 / 引用编号合法 / 图注长度与来源 /
图片文件存在 / docx 与源稿一致 / 插图台账齐全。

用法:
    python check_figures.py --md 07_课程论文/课程论文_源稿.md
    python check_figures.py --md 07_课程论文/课程论文_源稿.md --docx 07_课程论文/课程论文_样式版.docx
    python check_figures.py --md 07_课程论文/课程论文_源稿.md --ledger 03_研究设计/figures.json --fig-dir 08_论文插图

判据:
    - 图号从 1 起连续、无重号、出现顺序与编号一致（源稿与 docx 都查）
    - 每张图在正文至少被引用一次（`图N`，图注行与图片语法行不计）
    - 正文引用的编号都真实存在（不许引用不存在的图）
    - 图注 ≤15 字、不含「来源/引自/取自/转自/据」
    - 图注引注写 [@KEY]（不手打 [n]），且一处只引一篇
    - 图片文件能在源稿同级目录或 --fig-dir 找到
    - 给了 --docx 时：docx 图注编号集合 = 源稿；docx 图注数 = 图片数
    - 给了 --ledger 时：台账逐条对得上图号，sourceId/origin 非空、图片路径存在

退出码: 0 = 无 FAIL；1 = 有 FAIL。
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

IMG_LINE = re.compile(r"^[ \t]*!\[(.+)\]\(([^()]+)\)[ \t]*$")
FIG_NO = re.compile(r"^图\s*(\d+)")
REF_RE = re.compile(r"图\s*(\d+)(?![0-9])")
REF_HEADING = re.compile(r"^#{1,2}\s*参考文献")
SOURCE_WORDS = re.compile(r"(来源|引自|取自|转自|据)")
CAP_MAX = 15
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".emf", ".wmf"}
STATUS = []


def check(name, ok, detail=""):
    STATUS.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  {detail}" if detail else ""))
    return ok


def strip_caption(alt: str) -> str:
    t = re.sub(r"\[@[^\]]*\]", "", alt)
    t = re.sub(r"\[\d[\d,\-\s]*\]", "", t)
    t = re.sub(r"^图\s*\d+[\.\、\s]*", "", t)
    return t.strip()


def parse_md(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    body = lines
    for i, ln in enumerate(lines):
        if REF_HEADING.match(ln):
            body = lines[:i]
            break
    figs, content, skip = [], [], set()
    for i, ln in enumerate(body, 1):
        if i in skip:
            continue
        m = IMG_LINE.match(ln)
        if m:
            alt, target = m.group(1).strip(), m.group(2).strip()
            no = FIG_NO.match(alt)
            # 约定：图片块下一行紧跟图注块（`图N …`），图注带引注时以它为准
            cno = None
            if i < len(body):
                nxt = body[i].strip()
                nm = FIG_NO.match(nxt)
                if nm and (not no or nm.group(1) == no.group(1)):
                    alt = nxt
                    cno = int(nm.group(1))
                    skip.add(i + 1)
            figs.append({"no": cno if cno is not None else (int(no.group(1)) if no else None),
                         "alt": alt, "target": target, "line": i})
            continue
        content.append((i, ln))
    return figs, content


def check_numbering(where: str, nums: list[int]):
    dup = sorted(n for n, c in Counter(nums).items() if c > 1)
    gaps = sorted(set(range(1, len(nums) + 1)) - set(nums))
    ordered = nums == sorted(nums)
    check(f"{where}图号连续且唯一", not dup and not gaps and ordered,
          f"图号={nums}"
          + (f"  重号={dup}" if dup else "")
          + (f"  缺号={gaps}" if gaps else "")
          + ("" if ordered else "  出现顺序与编号不一致"))


def resolve_image(target: str, md_dir: Path, fig_dir: Path | None) -> Path | None:
    if not target or re.match(r"^[a-z]+://", target, re.I):
        return None
    p = Path(target)
    cands = [p] if p.is_absolute() else [md_dir / p]
    if fig_dir:
        cands.append(fig_dir / p.name)
    for c in cands:
        if c.exists():
            return c
    return None


def run(a) -> int:
    md = Path(a.md) if a.md else None
    docx = Path(a.docx) if a.docx else None
    ledger = Path(a.ledger) if a.ledger else None
    fig_dir = Path(a.fig_dir) if a.fig_dir else None
    nums: list[int] = []

    if md:
        if not md.exists():
            print(f"[err] 源稿不存在: {md}", file=sys.stderr)
            return 2
        figs, content = parse_md(md)
        recorded = [f for f in figs if f["no"] is not None]
        nums = [f["no"] for f in recorded]
        nos = set(nums)

        missing_no = [f["line"] for f in figs if f["no"] is None]
        check("源稿图片都有图号", not missing_no,
              f"图片 {len(figs)} 张" + (f"  无图号行={missing_no}" if missing_no else ""))
        if recorded:
            check_numbering("源稿", nums)

        counts, unknown = Counter(), set()
        for ln, text in content:
            for m in REF_RE.finditer(text):
                n = int(m.group(1))
                counts[n] += 1
                if n not in nos:
                    unknown.add(n)
        unreferenced = sorted(n for n in nos if counts.get(n, 0) == 0)
        check("每张图在正文被引用", not unreferenced,
              f"未被引用={unreferenced}" if unreferenced else f"引用 {sum(counts.values())} 处")
        check("正文引用编号都存在", not unknown,
              f"不存在的引用={sorted(unknown)}" if unknown else "")

        long_caps, sourced = [], []
        for f in recorded:
            cap = strip_caption(f["alt"])
            if len(cap) > CAP_MAX:
                long_caps.append((f["no"], len(cap)))
            if SOURCE_WORDS.search(cap):
                sourced.append((f["no"], cap))
        check(f"图注 ≤{CAP_MAX} 字", not long_caps,
              f"图注 {len(recorded)} 条" + (f"  超长={long_caps}" if long_caps else ""))
        check("图注不写来源", not sourced,
              f"带来源词={sourced}" if sourced else "")

        cap_multi, cap_manual = [], []
        for f in recorded:
            alt = f["alt"]
            if re.search(r"\[\d+(?:[,，\-–]\d+)*\]", alt):
                cap_manual.append((f["no"], alt))
            keys = [k.strip() for g in re.findall(r"\[@([^\]]+)\]", alt)
                    for k in g.split(";") if k.strip()]
            if len(keys) > 1:
                cap_multi.append((f["no"], len(keys)))
        check("图注一处只引一篇", not cap_multi,
              f"并列引注={cap_multi}" if cap_multi else "")
        check("图注引注写 [@KEY] 不手打编号", not cap_manual,
              f"手打编号={cap_manual}" if cap_manual else "")

        missing_files = []
        for f in recorded:
            hit = resolve_image(f["target"], md.parent, fig_dir)
            if hit is None:
                missing_files.append(f["target"])
            elif hit.suffix.lower() not in IMG_EXT:
                print(f"[warn] 非图片后缀: {hit}")
        check("图片文件都存在", not missing_files,
              f"找不到={missing_files}" if missing_files else "")

        # 源稿里图注与文件的一一对应（同号重复图注已在连续性里报）
        if not recorded:
            print("[warn] 源稿没有识别到带图号的图片")

    if docx:
        if not docx.exists():
            print(f"[err] docx 不存在: {docx}", file=sys.stderr)
            return 2
        from docx import Document
        d = Document(str(docx))
        caps, pics = [], 0
        for p in d.paragraphs:
            for node in p._p.iter():
                if node.tag.split("}")[-1] == "pic":
                    pics += 1
            m = FIG_NO.match(p.text.strip())
            if m:
                caps.append(int(m.group(1)))
        check("docx 图注数 = 图片数", pics == len(caps), f"图 {pics} 图注 {len(caps)}")
        if caps:
            check_numbering("docx", caps)
        if md and recorded:
            same = sorted(caps) == sorted(nums)
            check("docx 图注编号与源稿一致", same,
                  f"docx={sorted(caps)} 源稿={sorted(nums)}" if not same else "")

    if ledger:
        if not ledger.exists():
            print(f"[err] 台账不存在: {ledger}", file=sys.stderr)
            return 2
        try:
            data = json.loads(ledger.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            print(f"[err] 台账不是合法 JSON: {e}", file=sys.stderr)
            return 2
        entries = data if isinstance(data, list) else data.get("figures", [])
        ledger_nos, bad_source, bad_caption, bad_path, bad_license = [], [], [], [], []
        for e in entries:
            eid = str(e.get("id", ""))
            m = re.search(r"(\d+)", eid)
            no = int(m.group(1)) if m else None
            ledger_nos.append(no)
            if not (e.get("sourceId") or "").strip():
                bad_source.append(eid or "?")
            if not (e.get("origin") or "").strip():
                bad_source.append(eid or "?")
            cap = str(e.get("caption", ""))
            if cap and len(cap) > CAP_MAX:
                bad_caption.append((eid, len(cap)))
            if e.get("path"):
                if resolve_image(str(e["path"]), ledger.parent, fig_dir) is None:
                    bad_path.append(e["path"])
            if not (e.get("license") or "").strip():
                bad_license.append(eid or "?")
        clean = [x for x in ledger_nos if x is not None]
        check("台账条目与图号一一对应", clean == nums and len(clean) == len(ledger_nos),
              f"台账={ledger_nos} 源稿={nums}")
        check("台账来源与出处非空", not bad_source,
              f"缺 sourceId/origin={bad_source}" if bad_source else "")
        check(f"台账图注 ≤{CAP_MAX} 字", not bad_caption,
              f"超长={bad_caption}" if bad_caption else "")
        check("台账图片路径存在", not bad_path,
              f"找不到={bad_path}" if bad_path else "")
        if bad_license:
            print(f"[warn] 台账缺 license（图片无版权信息，需人工确认）: {bad_license}")

    n_fail = sum(1 for _, ok, _ in STATUS if not ok)
    print("=" * 50)
    print(f"{'READY' if n_fail == 0 else 'BLOCKED'}  失败 {n_fail}/{len(STATUS)}")
    print("注：通过只代表编号与文件层面一致，图文是否支撑论点仍需按 references/review-prompts.md 复核。")
    return 0 if n_fail == 0 else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default="", help="课程论文源稿 markdown")
    ap.add_argument("--docx", default="", help="构建后的 docx")
    ap.add_argument("--ledger", default="", help="插图台账 figures.json（可选）")
    ap.add_argument("--fig-dir", default="", help="图片目录（可选，源稿同级找不到时兜底）")
    return run(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
