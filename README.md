# paper-deck-pipeline

**一句话需求 → 成套学术交付**：文献检索入库 → 课程论文 → 汇报 PPT，一条流水线走完。

[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](paper-deck-pipeline/install/requirements.txt)

---

## 这是什么

一条**编排流水线**。你只说一句话（"帮我写篇关于 XX 的课程论文"），
它会：

1. **先问再做**——一组选择题确认要做哪几样（文献 / 论文 / PPT），一次性问完规格
2. **检索文献**——多库检索、筛年份和分区、下 PDF、导进 Zotero
3. **建证据台账**——抽全文、真读，每条论断挂到具体文献的具体页码
4. **写论文**——大纲 → 正文 → 去 AI 味 → **防御性写作全清（六类＋AI 金句句式）**
5. **排版交付**——套 Word 母版、Zotero 动态引注、导出 PDF、逐页目检
6. **出 PPT**——按你的模板出可编辑汇报稿

**它不替你做判断，它替你做重复劳动**。所有"已下载 / 已验证 / 已通过"都必须来自真实工具返回。

```text
你的一句话
   │
   ├─ S0 接单 ──► S1 检索 ──► S2 证据 ──► S3 大纲 ──► S4 写作
   │                                                      │
   │                              S5 引注排版 ◄────────────┘
   │                                    │
   │                              S6 质检交付 ──► .docx + .pdf
   │
   └──────────────────────────────────► S7 PPT ─────► .pptx + .pdf
```

---

## 5 分钟装好

```bash
git clone <本仓库地址>
cd paper-deck-pipeline

# 1) 装 skill + 内嵌子 skill + 引注样式 CSL
python paper-deck-pipeline/install/install.py
#    Windows: pwsh ./install.ps1

# 2) 装 Python 依赖
pip install -r paper-deck-pipeline/install/requirements.txt

# 3) 体检（缺什么它会告诉你）
python paper-deck-pipeline/install/check_deps.py
```

**还没完**，剩下三件是手工活，各有一篇图文步骤：

| 步骤 | 文档 | 大概耗时 |
|---|---|---|
| 装 Zotero + 4 个必备插件 + **引注样式** | [`docs/ZOTERO.md`](paper-deck-pipeline/docs/ZOTERO.md) | 20 min |
| 配 8 个 MCP | [`docs/MCP.md`](paper-deck-pipeline/docs/MCP.md) | 20 min |
| 装上游 PPT skill（83 MB，不内嵌） | [`docs/SKILLS.md`](paper-deck-pipeline/docs/SKILLS.md) | 5 min |

完整八步走完的教程在 **[`docs/INSTALL.md`](paper-deck-pipeline/docs/INSTALL.md)**。

---

## 装完你就有了什么

```text
<skills>/
├─ paper-deck-pipeline/          ← 主 skill（编排层）
├─ zotero-word-cite/             ┐
├─ docx-style-retypeset/         │
├─ humanize-paper/               │ 内嵌子 skill
├─ clean-user-facing-text/       │ （install.py 自动装）
├─ chem-formula-format/          │
├─ mcp-call-recipes/             │
├─ ref-downloader/               │
└─ remove-ai-marks/              ┘

<ZOTERO_DATADIR>/styles/
└─ gbt7714-2015-bilingual-nouppercase-nourldoi.csl   ← 引注样式（自动装）
```

---

## 默认的写作与交付口径

不指定就按这套走；想改随时说。

| 维度 | 默认口径 |
|---|---|
| 引注样式 | Zotero 样式 **GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）**（随包附 CSL，可换） |
| 字体 | 中文宋体 + 西文 Times New Roman |
| 图注 | **≤ 15 字**、不写来源、末尾只放上标引注；一处引多篇渲染成 `[2,3]` |
| **防御性写作** | **零容忍，六类全清＋AI 金句句式黑名单，一个都不留**（预先否定 / 自我辩护 / 过度保留 / 推卸论证 / 重复限定 / 概念自我防御；另有 14 条「先说一个 / 一句话 / 先分清两层」式金句壳，见 `references/writing.md` §3.6） |
| 句式 | **段首不许短句**，句号不许是该句第一个标点 |
| 标点 | **正文与标题一律不用中文冒号**，分号尽量不用 |
| 目录 | 编号目录（`01_pdfs/` … `09_PPT/`），过程文件不进根目录 |
| PPT | 张数与配色随模板；张数一律开工问卷里让用户确认；配色默认沿用模板自带色系 |

那套引注样式**不是官方 GB/T 原版**：作者名不大写（`et-al-min=4` 起用"等"）、期刊论文不输出 DOI/URL、每条单行。
这三点正是它跟官方版的区别，改样式时别改回去。

---

## 目录

```text
paper-deck-pipeline/
├─ README.md                     ← 你在这
├─ LICENSE                       ← Apache-2.0
├─ NOTICE.md                     ← 版权声明
├─ THIRD_PARTY_NOTICES.md        ← 第三方组件与授权（分发前必读）
├─ install.sh / install.ps1      ← 一键安装包装
└─ paper-deck-pipeline/
   ├─ SKILL.md                   ← 编排层主文件（铁律 + 门槛）
   ├─ docs/
   │  ├─ INSTALL.md              ← 从 0 开始（主入口）
   │  ├─ ZOTERO.md               ← Zotero + 插件 + 引注样式
   │  ├─ MCP.md                  ← 8 个 MCP 配置与铁律
   │  ├─ SKILLS.md               ← 子 skill 分工与安装
   │  ├─ ARCHITECTURE.md         ← S0–S7、数据流、怎么拆包
   │  └─ DEPENDENCIES.md         ← 依赖与授权
   ├─ references/                ← 各阶段怎么干（11 篇）
   ├─ scripts/                   ← 9 个脚本（零硬编码路径）
   ├─ assets/
   │  ├─ paper-project.template.json   ← 契约模板
   │  ├─ 模版_占位.docx                ← 占位母版（请换成你自己的）
   │  └─ styles/*.csl                  ← 引注样式
   └─ install/
      ├─ install.py              ← 一键安装器
      ├─ check_deps.py           ← 依赖体检
      ├─ requirements.txt
      └─ vendor/                 ← 8 个内嵌子 skill
```

---

## 依赖一览

| 类别 | 必需 | 内容 |
|---|---|---|
| 软件 | ✅ | Python ≥3.8、Node ≥18、Zotero 7+、中文字体（宋体/黑体/Times New Roman） |
| 软件 | 🟡 | Microsoft Edge（下载文献）、LibreOffice（导 PDF）、WPS（可选） |
| Python 包 | ✅ | `python-docx`、`lxml`、`PyMuPDF`、`python-pptx` |
| MCP | ✅ | `zotero`、`reference`、`academic`、`searchlight`、`playwright`（+ `cas-journal`、`markitdown-pdfimg`、`wps` 可选） |
| 子 skill | ✅ | 8 个已内嵌；`ppt-master-skill`（83 MB）需单独装 |

⚠️ **`PyMuPDF` 是 AGPL-3.0**，`citeproc-js` 是 CPAL/AGPL 双许可。
个人、学术、开源场景都没问题；**闭源商业分发前请先看 [`docs/DEPENDENCIES.md` §3](paper-deck-pipeline/docs/DEPENDENCIES.md)**。

---

## 设计上的几条硬规矩

1. **先问再做**——S0 接单没完成，不许开始检索。
2. **"大纲"永远指课程论文大纲**——绝不输出教学大纲/课程大纲/授课安排。
3. **文献必须有 PDF 且真读**——只读摘要不算读过；引用的每个论断要能指到页码。
4. **引注只写 `[@KEY]`**——参考文献表由脚本从 Zotero 生成，**禁止手打**。
5. **只用样式，不写直接格式**——唯一例外是上下标。
6. **防御性写作零容忍**——六类＋AI 金句句式全清；**有材料支撑的边界条件不算防御性写作，必须保留**，别拿它当豁免借口。
7. **不编造**——任何"已下载/已验证/已通过"都必须来自本轮真实工具返回。
8. **交付前重算字节数与 SHA256**，清理临时目录，旧稿移入 `99_归档_旧稿/` 而不是删除。

完整铁律见 [`SKILL.md` §0](paper-deck-pipeline/SKILL.md)。

---

## 二次开发

| 想干的事 | 看哪 |
|---|---|
| 加一条语言禁令 | `references/writing.md` §3.5 + `scripts/lint_language.py` |
| 换引注样式 | `assets/styles/` + `zotero-word-cite/styles.json` + `SKILL.md` 铁律 4 |
| 加一个子 skill | [`docs/SKILLS.md` §6](paper-deck-pipeline/docs/SKILLS.md) |
| 加一个 MCP | [`docs/MCP.md`](paper-deck-pipeline/docs/MCP.md) |
| 拆成独立包 | [`docs/ARCHITECTURE.md` §6](paper-deck-pipeline/docs/ARCHITECTURE.md) |
| 换母版 | 放好 `.docx` 即可，`assets/模版_占位.docx` 只是占位样例 |

---

## 常见问题

**Q：一定要装 Zotero 吗？**
要。没有 Zotero 就出不了 Word 引注域，只能手打参考文献——手打的编号和格式必然对不上。

**Q：一定要那个 PPT skill 吗？**
要做 PPT 就必须装（它 83 MB，没内嵌在包里）。不想装就只做文献和论文，S7 直接跳过。

**Q：母版能不给吗？**
能，会用随包的占位母版跑通全流程。但学校母版通常还有页眉页脚、页码域、封面格式，
**占位母版替代不了**，强烈建议自己放一份。

**Q：为什么不用 Better BibTeX？**
本流水线用 Zotero 条目的 8 位内部 key（`[@ABCD1234]`），不依赖 BBT 的 citekey。

**Q：能只做其中一两样吗？**
能。S0 问卷里勾哪几样就只跑哪几样。

---

## 授权

本仓库**自身代码**与 4 个原创子 skill 以 **Apache License 2.0** 发布，见 [`LICENSE`](LICENSE)。

`install/vendor/` 下另有 4 个子 skill 改编自上游 MIT 项目（`humanize-paper`、`clean-user-facing-text`、
`remove-ai-marks`、`ref-downloader`），**沿上游 MIT 许可，不受 Apache-2.0 覆盖**——各自的目录里保留了
上游 `LICENSE` 原文与 `NOTICE.md`。

其余第三方组件与素材（引注样式 CSL、citeproc-js）各有授权，
**分发前请读 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)**。

引注样式 CSL：**© 牛耕田**（贡献者 韩小土、Zeping Lee），**CC BY-SA 3.0**，
来源 [zotero-chinese.com/styles](https://zotero-chinese.com/styles/)。
