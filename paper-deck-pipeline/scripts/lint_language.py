#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""语言体检：报出 AI 味 / 防御性写作 / 违规标点 / 段首短句。

用法:
    python lint_language.py 07_课程论文/课程论文_源稿.md
    python lint_language.py 07_课程论文/课程论文_源稿.md --strict
    python lint_language.py 07_课程论文/课程论文_源稿.md --min-lead 25

检查项:
  - 六类防御性写作（预先否定 / 自我辩护 / 过度保留 / 推卸论证 / 概念自我防御 / 免责声明）
  - AI 金句句式（writing.md §3.6）：开场白「先说一个 / 就两点 / 一句话 / 先分清两层」等、
    翻倍夸张、口语金句词——句式形状（对仗 / 双否定 / 台阶）机器抓不全，须人工通读
  - 段首短句：段落第一句不足 --min-lead 个汉字，或句号是该句第一个标点
  - 中文冒号（正文零容忍）与分号（尽量不用）
  - AI 味黑名单、图注带来源、占位符
参考文献区（`## 参考文献` 之后）整体跳过，那里是 Zotero 生成的域内容。
标签行（摘要 / 关键词 / Abstract）整行豁免，「关键词：甲；乙」里的冒号分号是著录格式，不算违规。

退出码: 0 = 无 ERROR；1 = 有 ERROR（--strict 时 WARN 也算 1）
"""
import argparse
import re
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，强制 UTF-8 输出，避免中文乱码（必须在 argparse 之前）
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heading_rules as hr  # noqa: E402

# Markdown 标题层级 → heading_rules 的层级键（与 build_paper.py 的映射一致）
MD_LEVELS = {1: "title", 2: "h1", 3: "h2", 4: "h3"}
# 标题行由 heading_rules 判冒号/分号，这里不再重复报
DEDUP_ON_HEADING = {"中文冒号", "分号"}

# (级别, 名称, 正则, 处理建议)
RULES = [
    # —— 硬错误 ——
    ("ERROR", "破折号", r"——", "改成逗号或拆句"),
    ("ERROR", "不是而是", r"不是[^。；\n]{1,40}而是", "改成肯定句直述"),
    ("ERROR", "而非", r"而非", "改成「而不是」或直述"),
    ("ERROR", "总起句", r"^[^。\n]{2,30}(是|作为)[^。\n]{0,20}(的)?(重要|关键|核心|基础)",
     "删掉这句总起，直接从内容开始"),

    # —— 六类防御性写作 ——
    ("ERROR", "防御1·预先否定", r"并非|不等于|并不等于|并不意味",
     "删掉否定铺垫，直接正面陈述"),
    ("ERROR", "防御2·自我辩护",
     r"本文(不据此|仅|只)|限于篇幅|囿于|受资料限制|受数据限制|由于资料有限|资料所限|本文不打算|本文不试图",
     "全删；做没做什么由正文自己说话"),
    ("ERROR", "防御3·过度保留",
     r"尚不能(判定|确定|认定)|不宜径作定论|不宜过早|尚待|有待(进一步)?(研究|探讨|检验|验证)|尚需|难以(断言|定论)|仅供参考|尚不清楚",
     "有材料就下判断，改成「目前能判定的是……」并给依据"),
    ("ERROR", "防御4·推卸论证",
     r"不排除|一种可能是|另一种可能是|或许还|也许还|可能还因为|当然也可能",
     "只保留证据最强的一种解释，其余删除"),
    ("ERROR", "防御6·概念自我防御", r"不代表|并非指|并不指",
     "删掉「不代表什么」，改成正面的定义加证据"),
    ("ERROR", "免责声明", r"需要说明的是|应当指出的是|值得一提的是",
     "删"),

    # —— AI 金句句式（writing.md §3.6，用户 2026-12-14 新增；开场白与口语词可机判，句式形状人眼过）——
    ("ERROR", "AI金句开场白",
     r"先说一个[，：]|就两点[，：]|一句话[，：]|先分清两层|别把顺序读反|结论先不急着下"
     r"|先承认[^。\n]{0,15}再否认|与其先[^。\n]{0,10}不如先把",
     "删掉金句开场白，直接写内容本身（writing.md §3.6）"),
    ("ERROR", "AI金句·翻倍夸张", r"翻[一二三四五六七八九十百千万\d]+倍",
     "夸张倍数换成真实数字与来源，别拿「翻十倍」当论证"),
    ("WARN", "AI金句口语词", r"单拎出来|两头都不沾|得自己补|占大头|弄不动|无从谈起",
     "口语金句词，落成有证据的陈述句（writing.md §3.6）"),

    # —— 标点（用户点名，优先级最高）——
    ("ERROR", "中文冒号", r"：", "正文与标题一律不许有冒号：改「，即」或顺下来"),
    ("WARN", "分号", r"；", "尽量拆成两句；只有三项以上并列才留"),

    # —— 其余 AI 味 ——
    ("ERROR", "图注带来源", r"^图\s*\d+[^\n]{0,40}(来源|引自|取自|转自|据)", "图注不写来源，只写上标引注"),
    ("ERROR", "相邻引注", r"\[@[^\]\n]+\]\s*\[@",
     "两篇并引写成一个标记 [@A; @B]，渲染成 [1,2]；禁止写成 [@A][@B]"),
    ("WARN", "数字并引相邻", r"\]\s*\[\s*\d",
     "相邻两个方括号编号是两处引注，合并成 [n,n] 一处引注（人工复核）"),
    ("ERROR", "占位符", r"(\[@KEY\]|\[@\]|TODO|XXX|待补|此处插)", "未完成的引用键或占位符"),
    ("WARN", "值得注意的是", r"值得注意的是", "删"),
    ("WARN", "综上所述", r"综上所述", "删或改「因此」"),
    ("WARN", "总而言之", r"总而言之", "删"),
    ("WARN", "在一定程度上", r"在一定程度上", "删"),
    ("WARN", "不难发现", r"不难(发现|看出)", "删"),
    ("WARN", "众所周知", r"众所周知", "删"),
    ("WARN", "显而易见", r"显而易见", "删"),
    ("WARN", "如上所述", r"如上所述", "删"),
    ("WARN", "从某种意义上", r"从某种意义上", "删"),
    ("WARN", "说教应该", r"[。；\n]\s*(我们|研究者|学界|未来)[^。\n]{0,20}(应该|应当|必须|需要)",
     "删掉说教，改成陈述"),
    ("WARN", "xx与xx标题", r"^#{1,3}\s*(?:[一二三四五六七八九十\d]+[、.．]\s*)?[^#\s与]{2,6}与[^#\s]{2,6}\s*$",
     "标题避免「A与B」并列式，改成一个判断句（人工复核）"),
    ("WARN", "本节将", r"(本节|本文)(将|拟)(介绍|讨论|分析|阐述)", "删掉导航句"),
    ("WARN", "首先其次", r"^\s*(首先|其次|再次|最后)[，,]", "删掉序号词，让逻辑自然衔接"),
    ("WARN", "加粗滥用", r"\*\*[^*\n]{15,}\*\*", "正文加粗只用于「摘要」「关键词」标签"),
]

# 段落内反复出现的保留性措辞（六类之「重复限定」）
HEDGE_WORDS = re.compile(r"可能|或许|不宜|尚待|尚需|有待")

SENT_END = "。！？"
INNER_PUNCT = "，、；：,"

# 标签行（摘要 / 关键词 / Abstract）是学术著录格式的一部分，
# 「关键词：甲；乙；丙」里的冒号与分号是规范用法，不算正文违规，整行豁免。
LABEL_LINE = re.compile(
    r"^\s*(\*\*|__)?\s*(摘\s*要|关键词|Key\s*words|Keywords|Abstract)\s*(\*\*|__)?\s*[：:]",
    re.I,
)


def is_label_line(line):
    return bool(LABEL_LINE.match(line))


def ref_mask(lines):
    """返回一个函数，判断某 1-based 行号是否落在参考文献区。"""
    ranges = []
    start = None
    for i, line in enumerate(lines, 1):
        if re.match(r"^#{1,6}\s*参考(文献|书目)", line):
            start = i
        elif start is not None and re.match(r"^#{1,6}\s", line):
            ranges.append((start, i))
            start = None
    if start is not None:
        ranges.append((start, len(lines) + 1))

    def masked(ln):
        return any(a <= ln < b for a, b in ranges)

    return masked


def split_paragraphs(lines, masked):
    """按空行分段，跳过标题 / 列表 / 表格 / 图片 / 参考文献区。"""
    paras = []
    buf, start = [], None
    for i, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if masked(i):
            if buf:
                paras.append((start, "\n".join(buf)))
            buf, start = [], None
            continue
        if not line.strip():
            if buf:
                paras.append((start, "\n".join(buf)))
            buf, start = [], None
            continue
        s = line.lstrip()
        special = (
            re.match(r"^#{1,6}\s", s)
            or s.startswith("|")
            or s.startswith("![")
            or re.match(r"^([-*+>]|\d+[.、．])\s", s)
        )
        if special:
            if buf:
                paras.append((start, "\n".join(buf)))
            buf, start = [], None
            continue
        if not buf:
            start = i
        buf.append(line)
    if buf:
        paras.append((start, "\n".join(buf)))
    return paras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--min-lead", type=int, default=20,
                    help="段首句最少汉字数，默认 20")
    a = ap.parse_args()

    p = Path(a.path)
    if not p.exists():
        print(f"[err] 文件不存在: {p}", file=sys.stderr)
        return 2

    lines = p.read_text(encoding="utf-8").splitlines()
    masked = ref_mask(lines)
    hits = []

    # 行级：标题行先过 heading_rules（长度 / 学术化 / 口语词），再过通用规则
    for i, line in enumerate(lines, 1):
        if not line.strip() or masked(i) or is_label_line(line):
            continue
        is_heading = False
        if re.match(r"^#{1,4}\s", line):
            hashes = len(line) - len(line.lstrip("#"))
            if hashes in MD_LEVELS:
                is_heading = True
                for it in hr.analyze(line, MD_LEVELS[hashes]):
                    hits.append((it["level"], i, it["name"], line.strip()[:90], it["advice"]))
        for level, name, pattern, advice in RULES:
            if is_heading and name in DEDUP_ON_HEADING:
                continue
            if re.search(pattern, line):
                hits.append((level, i, name, line.strip()[:90], advice))

    # 段落级
    for start, text in split_paragraphs(lines, masked):
        lead = text.strip().split("\n")[0].strip()
        if not lead:
            continue
        # 标签行与图注不按正文段落判
        if is_label_line(lead) or re.match(r"^(摘\s*要|关键词|Abstract|Key ?words|图\s*\d+)", lead, re.I):
            continue
        # 极短且无任何标点的行（如关键词词条）按标签处理
        if not re.search(r"[。！？，、；：]", lead) and \
                len(re.findall(r"[\u4e00-\u9fff]", lead)) < 10:
            continue
        m = re.match(rf"([^{re.escape(SENT_END)}]*)([{re.escape(SENT_END)}])", lead)
        first = m.group(1) if m else lead
        han = len(re.findall(r"[\u4e00-\u9fff]", first))
        if han < a.min_lead:
            hits.append(("ERROR", start, "段首短句",
                         first[:60], f"段首句只有 {han} 字，不足 {a.min_lead}：把首句写长，带逗号推进"))
        elif not any(ch in INNER_PUNCT for ch in first):
            hits.append(("ERROR", start, "段首句号为首标点",
                         first[:60], "首句在句号前没有任何逗号：补一个停顿，别一句就打完"))

        n_hedge = len(HEDGE_WORDS.findall(text))
        if n_hedge >= 3:
            hits.append(("ERROR", start, "防御5·重复限定",
                         f"本段保留性措辞 {n_hedge} 次",
                         "一段最多一次「可能/或许/不宜/尚待」，其余改肯定句"))

    n_err = sum(1 for h in hits if h[0] == "ERROR")
    n_warn = sum(1 for h in hits if h[0] == "WARN")

    for level, ln, name, text, advice in hits:
        print(f"[{level}] L{ln} {name}: {text}")
        print(f"        -> {advice}")

    print("-" * 50)
    print(f"ERROR {n_err}  WARN {n_warn}")
    if n_err:
        return 1
    if a.strict and n_warn:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
