# 架构：S0–S7 怎么串、数据怎么流

## 1. 全景

| 阶段 | 名称 | 必读 | 主要动作 | 出门门槛 |
|---|---|---|---|---|
| **S0** | 接单 | `references/intake.md`、`references/mcp-setup.md` | 开局体检 MCP 七件套（wps 可选） → 问做哪几样（多选）→ 一次性问完规格 → 开工前补装 MCP → 写契约 | 契约无空缺、MCP 七件套就位（或已如实说明降级）、用户回「开工」 |
| **S1** | 检索 | `references/search.md` | Europe PMC / playwright 巡站 / DOI 反查，建候选池 | 篇数与年份达标，每篇有 PDF 或确定可下 |
| **S2** | 证据 | `references/evidence.md` | 抽全文 → 精读 → 写证据摘要 + claims 台账 | 每条论断有 sourceId + 页码 |
| **S3** | 大纲 | `references/outline.md` | 论证主线 → 一级/二级标题 + 字数分配 | 标题数、字数预估、每节证据对应；题名与各级标题过 `check_headings.py`（0 命中） |
| **S4** | 写作 | `references/writing.md` | 写前读去 AI 味规约 → 初稿 → 洗稿 → 六类防御性写作＋AI 金句句式逐句清 | 字数达标、语言黑名单 0 命中、防御性写作（六类＋AI 金句句式）0 命中、段首短句 0 处、中文冒号 0 处、标题写法 0 命中、引注全为 `[@KEY]` |
| **S5** | 引注排版 | `references/docx.md` | build → zcite → postprocess → verify | 域计数对齐、无 `[@` 残留、样式零直接格式 |
| **S6** | 质检交付 | `references/qa.md`、`references/review-prompts.md` | `verify_docx --contract` + `check_figures` + `check_headings` + `lint_language` + `fix_ref_indent --check` + 渲染目检 + `paper_audit` + P1/P2/P5 语义复核 | 0 阻塞，无 RED，PDF 逐页看过 |
| **S7** | PPT | `references/ppt.md` | 解析模板 → page_plan → 改 SVG → 导出 | lint 清零、quality gate 通过、SHA 重算 |

只做其中几样时，按契约的 `deliverables` 跳过不相干阶段；**S0 永远是第一站**。

---

## 2. 目录结构

项目目录固定编号，过程文件不进根目录：

```text
<课程目录>/<项目目录>/
├─ paper-project.json          契约 + 台账（sources/claims/figures/checks/progress）
├─ 01_pdfs/                    01_Lin2025_PMC1234567.pdf
├─ 02_markdown/                全文抽取 txt + 00_文献精读证据摘要.md
├─ 03_outline/                 课程论文大纲.md / .docx
├─ 04_zotero_logs/             导入清单、key 映射、勘误记录
├─ 05_tools/                   build_paper.py、模版_副本.docx、中间件/
├─ 07_课程论文/                源稿.md、定稿.docx、定稿.pdf、交付说明.md
├─ 08_论文插图/                png + 插图来源.md
├─ 09_PPT/                     PPT 工程 + 定稿.pptx / .pdf
├─ .tmp_*/                     中间件与预览图（交付前清）
└─ 99_归档_旧稿/
```

**`paper-project.json` 是唯一状态源**。它既是契约，也是台账，也是断点续跑的依据。

---

## 3. 契约与台账结构

`assets/paper-project.template.json` 是模板。四个关键字段：

| 字段 | 作用 | 谁写 |
|---|---|---|
| `requirements` | 硬性规格（篇数、年份下限、字数区间、是否要摘要/关键词/插图/PDF/Zotero/动态引注） | S0 问卷 |
| `templates` | 母版与 PPT 模板来源、`pptxSlides`（PPT 张数，必须用户点头） | S0 模板自检 |
| `sources[]` | 文献台账：`zoteroKey` / `collectionKey` / `pdfPath` / `pdfVerification` / `readLevel` | S1–S2 |
| `claims[]` | 论断台账：`sourceIds` + `location`（页码/图号）+ `verified` | S2–S4 |
| `figures[]` | 插图台账：`sourceId` / `sourceLocator` / `origin` / `caption`（≤15 字）/ `license` | S4–S6 |
| `checks[]` | 每层质检的结论与证据 | S6 |
| `progress` | 当前阶段、已完成项、阻塞项、下一步 | 全程 |

**台账是给机器看的，也是给审计看的**。`paper_audit` 会拿它和正文对账：
正文里出现 `[@KEY]`，台账里必须有这个 key 的 source；正文里有一张图，台账里必须有它的来源和授权。

---

## 4. 各阶段的数据流

```text
S0  需求 ────────────────► paper-project.json（requirements/templates）
                              │
S1  主题 ──MCP 检索──────► sources[]（题录 + PDF 路径 + Zotero key）
                              │
S2  PDF ──抽全文──► 精读 ──► claims[]（每条挂 sourceId + 页码）
                              │
S3  claims[] ──聚类──► 大纲（每节挂 claims）
                              │
S4  大纲 ──写稿──► 正文（含 [@KEY] 图注）  ──lint_language.py──► 门槛
                              │
S5  正文 ──build_paper.py──► .docx ──zcite_docx.py──► 引注域 + 参考文献表
                              │                    └─postprocess_paper.py──► 样式归位
                              │                    └─verify_docx.py──► 域计数/直接格式核对
S6  .docx ──verify_docx/check_figures──► .pdf ──逐页目检 + qa.md + paper_audit + review-prompts──► 交付
                              │
S7  模板.pptx ──page_plan──► SVG 改稿 ──ppt-master──► 定稿.pptx/.pdf
```

**关键不变量**：正文里的 `[@KEY]` 必须和 `sources[].zoteroKey` 严格一致。
对不上时 S5 的域计数检查会直接报错——这比交付后才发现参考文献缺条强。

---

## 5. 脚本一览

| 脚本 | 阶段 | 干什么 | 依赖 |
|---|---|---|---|
| `scripts/check_templates.py` | S0 | 探测论文母版与 PPT 模板，打印用哪一份 | — |
| `scripts/count_chars.py` | S0/S4 | 数汉字数（按契约区间判定） | — |
| `scripts/extract_pdf.py` | S2 | PDF → 文本 | PyMuPDF |
| `scripts/heading_rules.py` | S3/S4/S6 | 标题判据（字数档位、口语词、人称、标点、导航句）；被 `lint_language` / `verify_docx` / `check_headings` 共用 | — |
| `scripts/check_headings.py` | S3/S4/S6 | 对大纲 `.md` 或成品 `.docx` 查题名与各级小标题，逐条打印 | — |
| `scripts/ref_indent.py` | S5/S6 | 参考文献悬挂缩进口径：固定磅值、制表位、`[n]` 后制表符；被 `postprocess_paper` / `verify_docx` / `fix_ref_indent` 共用 | — |
| `scripts/fix_ref_indent.py` | S6 | 修既有 `.docx` 的文献缩进（`--check` 只查）；模板与旧稿返修 | python-docx |
| `scripts/lint_language.py` | S4 | 语言黑名单 + 六类防御性写作 + AI 金句开场白（writing.md §3.6） + 段首短句 + 中文冒号 + 标题写作 | — |
| `scripts/build_paper.py` | S5 | Markdown + 母版 → `.docx`（套样式，不写直接格式） | python-docx |
| `scripts/postprocess_paper.py` | S5 | 引注后处理（样式归位 + 参考文献悬挂缩进与制表符） | python-docx |
| `scripts/verify_docx.py` | S5 | 域计数、`[@` 残留、直接格式核对 | python-docx |
| `scripts/render_pdf.py` | S6 | `.docx` → `.pdf` + 渲染页图 | PyMuPDF / LibreOffice |
| `scripts/deck_fill.py` | S7 | PPT 模板填充 | python-pptx |

**主 skill 的脚本零 subprocess、零硬编码路径**，全部走环境变量或入参。

---

## 6. 怎么拆成独立包

想把它拆小，下面是最省事的切法（按依赖耦合度分，不是按功能分）：

| 包 | 依赖 | 能否单独 pip 装 | 说明 |
|---|---|---|---|
| **`chinese-academic-lint`** | **零依赖**（纯标准库） | ✅ 最容易 | 把 `scripts/lint_language.py` 抽出来做独立 CLI。传播入口，别的项目也能用 |
| **`paper-docx-toolkit`** | `python-docx` + `lxml` | ✅ | `build_paper` / `postprocess` / `verify` / `docx-style-retypeset` 合并。**与 Zotero 解耦** |
| **`paper-zotero-cite`** | Node + `citeproc-js` | 🟡 需带 CSL | `zotero-word-cite` + `styles/*.csl`。引注插件单独发，别的 Zotero 用户也能用 |
| **`paper-deck`**（编排器） | 上面三个 + MCP | — | 只留铁律、门槛、问卷、目录规范、交付清单 |

**拆分的真实难点不在代码，在三处耦合**：

1. **引注样式与正文格式耦合**：`zcite_docx.py` 插入的域，样式由母版决定；母版一改，域位置和悬挂缩进都要重算。
   → 拆的时候把"域生成"和"段落排版"用一层接口隔开（输入 docx + key 映射，输出 docx）。
2. **PPTX 与 PPT-master 耦合**：PPTX 生成完全依赖上游的路由与脚本，不能自己重写一套。
   → 保持**薄适配**：只做模板探测 + page_plan 产出，不碰 PPT-master 的内部实现。
3. **母版耦合**：Word 样式名（如 `Heading 1`、自定义的 `参考文献`）在母版里可能不叫这个。
   → 拆包时把"样式名映射"抽成可配置表，而不是硬编码。

---

## 7. 扩展点

| 想加什么 | 改哪里 |
|---|---|
| 换一个引注样式 | `assets/styles/` 放新的 `.csl` + 改 `zotero-word-cite/styles.json` + 改主 SKILL.md 铁律 4 |
| 加一条语言禁令 | `references/writing.md` §3.5 + `scripts/lint_language.py` 加正则 |
| 加一条标题禁令 / 改字数档位 | `scripts/heading_rules.py`（只改这一处，`lint_language`、`verify_docx`、`check_headings` 同时生效）+ `references/writing.md` §2.1 的字数表 |
| 改文献缩进口径 | `scripts/ref_indent.py` 的 `REF_HANG_PT`（同时改 `references/docx.md` 的样式表）；模板里改完跑 `fix_ref_indent.py <模板> --style-only` |
| 换检索源 | `references/search.md` + 加一个 MCP |
| 加一个子 skill | 见 [`SKILLS.md` §6](SKILLS.md) |
| 换 PPT 上游 | `references/ppt.md` §0 的入口表 + `PAPER_SKILL_ROOT` |
| 改目录结构 | `references/intake.md` + SKILL.md §3 + `scripts/check_templates.py` |
| 加一层质检 | `references/qa.md` + `paper_audit` 的 `checks[]` |

---

## 8. 断点续跑

契约里的 `progress` 就是断点：

```json
"progress": {
  "stage": "draft",
  "completed": ["S0 接单完成", "S1 检索完成 15 篇", "S2 证据台账 42 条"],
  "blockers": [],
  "nextAction": "写 S3 大纲"
}
```

会话断了、机器重启了、想换个模型接着写——读契约的 `progress` 就能续上，**不用从头再来**。
`blockers` 里写清楚卡在哪（例如"某篇 PDF 下不到"），下次接着处理。
