#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""标题体检判据：题名与各级小标题必须简短、学术化、书面语。

同一套数字与词表被三处调用，保证口径不会各写一套：
  - lint_language.py   Markdown 源稿（`#` 题名、`##`/`###`/`####` 各级小标题）
  - verify_docx.py     docx 交付（Title / Heading 1 / Heading 2 / Heading 3）
  - check_headings.py  独立 CLI，S3 大纲阶段与 C07 判据用

字数按「汉字数 + 英文单词数」计（`Transformer` 算 1，`基于` 算 2），
先剥掉 `一、` `1.2` `（三）` 这类编号与 Markdown 的 `#`、加粗记号再数。

分级：
  ERROR  非改不可（口语词、第二人称、问号感叹号、冒号分号、导航句、超硬上限）
  WARN   建议改（超建议字数、逗号、副标题破折号、浅谈初探式、第一人称、语气词收尾）
"""
from __future__ import annotations

import re

# 建议字数 / 硬上限（汉字计，英文单词按 1 计）
# 一、二、三级小标题共用同一个字数档，不因层级深浅加减字数；只有题名另一档。
LIMITS = {
    "title": (15, 20),
    "sub": (11, 15),
}


def limit_for(level: str) -> tuple[int, int]:
    """返回该层级的 (建议, 硬上限)；h1/h2/h3 一律走 "sub" 档。"""
    return LIMITS["title"] if level == "title" else LIMITS["sub"]
LEVEL_NAMES = {
    "title": "论文标题",
    "h1": "一级标题",
    "h2": "二级标题",
    "h3": "三级标题",
}

# 编号前缀：一、 / （一） / 1.2 / 第3章 / # 与 ** 记号
PREFIX_RE = re.compile(
    r"^\s*(?:#{1,6}\s*)?(?:\*\*|__)?\s*(?:"
    r"第[一二三四五六七八九十百零\d]+[章节部分]\s*"
    r"|[一二三四五六七八九十百]+[、．.]\s*"
    r"|[（(][一二三四五六七八九十百零\d]+[）)]\s*"
    r"|\d+(?:\.\d+)*[、．.]?\s+"
    r"|\d+(?:\.\d+)+[、．.]?\s*"
    r")?"
)

HAN = re.compile(r"[\u4e00-\u9fff]")
WORD = re.compile(r"[A-Za-z][A-Za-z0-9\-]*")

# —— 硬错误词表：一眼就是口语、标题里不该出现的 ——
COLLOQUIAL = re.compile(
    r"咋|啥|咱|呗|喔|哦|哟|哈|嗷|呃|嘛"
    r"|说白了|聊聊|说说|看看|想想|搞懂|搞定|弄懂|搞明白|整明白"
    r"|干货|必看|必读|揭秘|手把手|碎碎念|吐槽|安利|踩坑|避雷|翻车|拿捏|主打|拉满"
    r"|爆款|神器|宝藏|保姆级|一文|带你|教你|秒懂|秒杀|全网|破防|上头|真香|绝绝子"
    r"|内卷|躺平|出圈|顶流|yyds|YYDS|速成|速览|盘点|解锁|玩转|硬核|行不行|能不能|要不要",
)
# 第二人称：课程论文不是写给「你」看的
SECOND_PERSON = re.compile(r"你|您")
# 第一人称：标题里出现「我」基本是口语；「我国」是规范说法，放行
FIRST_PERSON = re.compile(r"我(?!国)|本人|笔者")
# 疑问与感叹：标题不是提问也不是口号
QUESTION_HARD = re.compile(r"[？?]|为什么|怎么办|怎么|咋样|行不行|能不能|要不要")
QUESTION_SOFT = re.compile(r"如何|怎样")
EXCLAIM = re.compile(r"[！!]|…")
# 导航句：标题不交代「本文要干什么」
NAVIGATION = re.compile(r"(本节|本文|本章|本部分)\s*(将|拟|主要|首先)")
# 浅谈初探式：不是硬错，但要提醒换成一个判断句
WEAK_TITLE = re.compile(r"浅谈|初探|漫谈|之我见|杂谈|漫议")
# 标题内标点：冒号分号与整体口径一致，零容忍；逗号偏口语，提醒
BAD_PUNCT = {"：": "冒号", ":": "冒号", "；": "分号", ";": "分号"}
WARN_PUNCT = {"，": "逗号", ",": "逗号", "、": "顿号"}
# 语气词收尾：……吧 / ……了 / ……呢
TAIL_PARTICLE = re.compile(r"[吧了呢啊呀]+\s*$")


def strip_numbering(text: str) -> str:
    """去掉编号前缀与 Markdown 记号，返回真正的标题文字。"""
    t = PREFIX_RE.sub("", (text or "").strip(" \t"))
    t = re.sub(r"\*\*|__|`", "", t)
    return t.strip()


def count_units(text: str) -> int:
    """汉字数 + 英文单词数。"""
    t = strip_numbering(text)
    return len(HAN.findall(t)) + len(WORD.findall(t))


def level_of_style(style_name: str) -> str | None:
    """docx 样式名 → 判据层级键；不是标题返回 None。"""
    s = (style_name or "").strip()
    if s in ("Title", "标题", "论文标题", "题名"):
        return "title"
    for lvl, key in ((1, "h1"), (2, "h2"), (3, "h3")):
        if s in (f"Heading {lvl}", f"标题 {lvl}", f"一级标题" if lvl == 1 else f"标题{lvl}"):
            return key
    return None


def analyze(text: str, level: str) -> list[dict]:
    """返回 [{level, name, advice}]，空列表表示这条标题合格。"""
    out: list[dict] = []
    raw = (text or "").strip()
    body = strip_numbering(raw)
    label = LEVEL_NAMES.get(level, "标题")
    if not body:
        return [{"level": "ERROR", "name": f"{label}为空",
                 "advice": "这一行只有编号或标点，补上标题文字"}]

    soft, hard = limit_for(level)
    n = count_units(raw)
    if n > hard:
        out.append({"level": "ERROR", "name": f"{label}超长",
                    "advice": f"「{body[:30]}」{n} 字，硬上限 {hard}：删修饰、去并列，压成一句判断"})
    elif n > soft:
        out.append({"level": "WARN", "name": f"{label}偏长",
                    "advice": f"「{body[:30]}」{n} 字，建议 ≤{soft}：再砍一轮修饰语"})

    m = COLLOQUIAL.search(body)
    if m:
        out.append({"level": "ERROR", "name": f"{label}含口语词",
                    "advice": f"「{m.group(0)}」不是书面语：换成学术表述或直接删"})
    m = SECOND_PERSON.search(body)
    if m:
        out.append({"level": "ERROR", "name": f"{label}用第二人称",
                    "advice": f"「{m.group(0)}」是对话语气：改成研究对象本身，不冲着读者说话"})
    m = FIRST_PERSON.search(body)
    if m:
        out.append({"level": "WARN", "name": f"{label}用第一人称",
                    "advice": f"「{m.group(0)}」：标题里不出现作者立场，改成客观陈述"})
    m = QUESTION_HARD.search(body)
    if m:
        out.append({"level": "ERROR", "name": f"{label}是疑问式",
                    "advice": f"「{m.group(0)}」：标题写成判断句或名词短语，不用提问"})
    m = QUESTION_SOFT.search(body)
    if m:
        out.append({"level": "WARN", "name": f"{label}带疑问词",
                    "advice": f"「{m.group(0)}」偏随笔式：改成陈述，如「X的生成机制」"})
    m = EXCLAIM.search(body)
    if m:
        out.append({"level": "ERROR", "name": f"{label}带感叹/省略",
                    "advice": f"「{m.group(0)}」删掉：学术标题不用感叹与省略号"})
    m = NAVIGATION.search(body)
    if m:
        out.append({"level": "ERROR", "name": f"{label}是导航句",
                    "advice": "删掉「本文将…」：标题直接给结论，不交代写作计划"})
    m = WEAK_TITLE.search(body)
    if m:
        out.append({"level": "WARN", "name": f"{label}浅谈式",
                    "advice": f"「{m.group(0)}」是旧式套话：换成一个可辩护的判断"})
    for ch, name in BAD_PUNCT.items():
        if ch in body:
            out.append({"level": "ERROR", "name": f"{label}含{name}",
                        "advice": f"标题不许有{name}：去掉，或改成陈述句"})
            break
    for ch, name in WARN_PUNCT.items():
        if ch in body:
            out.append({"level": "WARN", "name": f"{label}含{name}",
                        "advice": f"标题尽量不用{name}：并列项改成一个判断句"})
            break
    if body.endswith("。") or body.endswith("."):
        out.append({"level": "ERROR", "name": f"{label}句末加句号",
                    "advice": "标题不加句号"})
    if TAIL_PARTICLE.search(body) and not WEAK_TITLE.search(body):
        out.append({"level": "WARN", "name": f"{label}语气词收尾",
                    "advice": "标题以「吧/了/呢/啊」收尾像口头话：改成名词性收束"})
    return out


def summarize(issues: list[dict]) -> str:
    """把一条标题的问题压成一行，供 CLI 与脚本打印。"""
    return "；".join(f"[{i['level']}] {i['name']}（{i['advice']}）" for i in issues)
