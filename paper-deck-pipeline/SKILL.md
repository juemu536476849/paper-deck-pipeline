---
name: paper-deck-pipeline
description: >
  一句话需求直出成套学术交付的编排流水线，**主用途是写课程论文**（文献检索与汇报 PPT 是这条链的两端）。
  先用一组选择题确认「要做哪几样」（文献检索入库 / 课程论文 / 汇报 PPT），再一次性问完剩余规格，
  开工前自动体检并补装 MCP 七件套（zotero / reference / academic / searchlight / playwright / cas-journal / markitdown-pdfimg；除 wps 外全部必装，缺的本轮就装），
  随后自动跑完整链路：检索并下载 PDF → 精读建证据台账 → 写课程论文大纲 → 写正文 → 去 AI 味 →
  Zotero 动态引注 → 套 Word 样式母版排版 → 出 PDF → 按 PPT 模板出可编辑汇报 → 逐层质检交付。
  默认走一套成型的学术写作口径（引注用 Zotero 样式「GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）」（随包附 CSL，用户可换）、宋体+Times New Roman、图注≤15字、
  防御性写作零容忍（六类全清＋AI 金句句式黑名单，另禁段首短句、禁中文冒号、少用分号）、
  题名与各级小标题限字数且必须学术化（禁口语词、禁第二人称、禁疑问句与感叹号）、
  参考文献悬挂缩进用固定磅值（左=悬=22pt）且编号后必须是制表符、
  PPT 张数与配色随模板），张数一律在开工问卷里让用户确认，配色默认沿用用户模板自带色系。
  Use when the user asks 帮我写课程论文、根据这个主题找文献写论文、把论文做成汇报PPT、
  找文献并导入Zotero、一键出论文和PPT、从选题做到答辩材料、文献综述加汇报课件、
  literature search to paper and slides、course paper with Zotero citations、from one sentence to docx and pptx。
  Not for 只美化一页PPT、只给docx换样式、只下载一批PDF、只做去AI味改写、实验数据分析、代码开发、纯翻译。
---

# paper-deck-pipeline

把「找文献 → 写课程论文 → 做汇报 PPT」这条重复劳动固化成可复用流水线。
**主用途是写课程论文**：选题 → 检索 → 精读建证 → 写作 → 去 AI 味 → 引注 → 排版 → 答辩 PPT 一条链走完；
文献检索和汇报 PPT 是这条链的两端，可按需单独用其中一段。
本 skill 是**编排层**：它不重复实现排版引擎、引注引擎、PPT 引擎，而是决定**何时读哪个子 skill、跑哪个脚本、过哪道门槛**。

## 0. 不可违反的铁律

1. **先问再做**。S0 接单没完成，不许开始检索。
2. **「大纲」永远指课程论文大纲**。绝不输出教学大纲 / 课程大纲 / 教学计划 / 授课安排——这是历史上最严重的一次返工。
3. **文献必须有 PDF 且真读**。没拿到 PDF 的文献不进最终清单；只读摘要不算读过；引用的每个论断要能指到页码。
4. **引注只写 `[@KEY]`**。参考文献表由 `zcite_docx.py` 从 Zotero 生成，**禁止手打参考文献**（手打的格式对不上）。
   **一处只引一篇**：能拆成两句就各引一篇，尽量不写 `[@A; @B]` 并列；确需并列时最多两篇，且并列引注只能是少数。两篇并引必须写成一个标记 `[@A; @B]`，渲染成 `[1,2]`；出现 `[@A][@B]` 或 `[1][2]` 一律不合格（`verify_docx.py` 判失败）。
   **默认样式（用户不指定时一律用它，一字不差）**：Zotero 样式
   `GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）`，zcite 别名 `gbt7714-2015-bilingual`
   （`styles.json` 里 styleID `https://zotero-chinese.com/styles/GB-T-7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）`）。
   该样式的可核验特征：行内为**上标方括号编号** `[1]`／`[9,10]`（`vertical-align="sup"`、`prefix="[" suffix="]"`、`collapse="citation-number"`）；
   每条文献**单行**（不追加英文行）、题名后接 `[J]`／`[M]`、期刊项「刊名，年，卷（期）：页码」、
   **姓名不大写、无 URL、无 DOI**、`et-al-min=4` 起用「等」、编号列悬挂对齐（左缩进=悬挂=22pt + 编号后制表符，见铁律 14）。用户点名别的样式时才换。
5. **只用样式，不写直接格式**。唯一例外是上下标 `w:vertAlign`。加粗靠字符样式 `BoldLabel`，不靠 `run.bold`。
6. **图注 ≤15 字、不写来源、末尾只放上标引注**。图注引文献必须走 Zotero 域并上标（`图1 一句话[@KEY]`，不许手打 `[1]`），**一处只引一篇**；正文也尽量一处一篇，确需并列时写一个标记 `[@A; @B]`、渲染成 `[2,3]`，不能出现相邻的 `[2][3]`（判失败）。图号连续且唯一、每张图在正文至少引用一次；**交付前 `scripts/check_figures.py` 非 0 不得交付**。
7. **防御性写作零容忍，六类全清（硬性要求）**。S4 动笔前必须读
   `references/writing.md` §3 的六类判据（预先否定 / 自我辩护 / 过度保留 / 推卸论证 /
   重复限定 / 概念自我防御），命中即改，**一句都不许留**，不许以「学术严谨」「保留余地」放行。
   **§3.6 的 14 条 AI 金句句式（2026-12-14 用户新增）同属零容忍**：「先说一个 / 就两点 /
   一句话 / 先分清两层 / 别把顺序读反」这类开场白与对仗金句壳，命中即拆，落成有证据的陈述句。
   有材料支撑的边界条件不属于防御性写作，必须保留，别拿它当豁免借口。
   另两条同等硬性：**段首不许短句、句号不许是该句第一个标点**；
   **正文与标题一律不用中文冒号，分号尽量不用**。细则见 `references/writing.md` §3.5。
8. **PPT 走 ppt-master-skill 的 Edit Native PPTX 路由**；禁 AI 渲染图、禁卡通符号；**配色沿用模板自带色系**，只有用户明确要求改色才动。
   **制作全过程保持版式统一意识**，优先复用少量模板版式，同类页的标题位置、版心、字体字号、间距及装饰一致。
   **页内尽量不设小标题，解释性文字优先用简短连贯段落替代简单罗列要点**，不堆标题卡片、不搬论文长段；必要小标题/列表须在页计划中说明理由，页级主标题和章节过渡页不因此删除。
   **PPT 文字同样执行防御性写作零容忍（六类＋AI 金句句式，`references/writing.md` §3、§3.6）**，覆盖标题、正文、图注、表内文字及演讲备注；源文案与最终 PPTX 文本逐句复核，真实边界条件和不确定性必须保留，不得夸大证据。细则与独立验收门槛见 `references/ppt.md` §6–7、`references/qa.md` B17–B19。
9. **不编造**。任何「已下载 / 已验证 / 已通过」都必须来自本轮真实工具返回；拿不到就说拿不到。
10. **交付前重算字节数与 SHA256**，清理临时目录，旧稿移入 `99_归档_旧稿/` 而不是删除。
11. **MCP 七件套必须在位，缺了本轮就装**（`zotero` / `reference` / `academic` / `searchlight` / `playwright` / `cas-journal` / `markitdown-pdfimg`）。
    **读到本 skill 的第一步就是查这 7 个在不在位**：宿主已注册的 MCP 会在你的工具列表里留下
    `<server>__<tool>` 前缀（`zotero__` / `reference__` / `academic__` / `searchlight__` / `playwright__` / `cas-journal__` / `markitdown-pdfimg__`），
    看前缀就知道缺哪个。唯一可选的是 `wps__`（S6 的 WPS 操作，可用 LibreOffice 顶），缺了不算没配好。
    缺的**必须当场装上**——照 `references/mcp-setup.md` 走：装一个、注册一个、验一个，
    **不许**先开工后补，**不许**只丢一句「需要装 MCP」就往下走。
    确实装不上（没网、没权限、宿主不支持 stdio）：**先如实告诉用户**（哪个没装上、为什么、哪一段因此降级），
    把受影响阶段标成降级执行再继续；**严禁假装装好了**。
12. **开工先立执行清单，逐步走完**。S0 契约落盘后立刻按 `references/checklist.md` 生成 `qa/checklist.md`；
    此后每轮只推进清单里第一个非 ✅ 的必做项，先做后勾、勾选即留证，不许批量勾选、不许跳步。
    S6 与交付前跑 `scripts/check_checklist.py`，非 0 不得交付；契约变更则重生清单并说明作废项。
13. **题名与各级小标题必须简短、学术化**。字数按「汉字数 + 英文单词数」计：
    题名 ≤15（硬上限 20）；一、二、三级小标题共用一档 ≤11（硬上限 15），不按层级深浅加减字数。
    一律书面语：禁口语词（咱/啥/咋/搞定/干货/手把手/避雷…）、禁第二人称「你」、禁问号与感叹号、
    禁冒号分号与句末句号、禁「本文将…」导航句、不用「浅谈/初探/之我见」套话、不用「A与B」并列式。
    判据与词表只有一份，在 `scripts/heading_rules.py`；`lint_language.py` 与 `verify_docx.py` 都已内置。
    S3 出大纲、S4 出稿、S6 交付前各跑一次 `python scripts/check_headings.py <大纲|源稿|docx>`，非 0 不得进入下一步。
14. **参考文献悬挂缩进用固定磅值，不用「字符」**。左缩进 = 悬挂 = 22 pt，制表位同为 22 pt，
    `[n]` 之后必须是制表符 `<w:tab/>`，不能是空格；样式与条目上的 `hangingChars`／`leftChars`
    一律删掉。原因：字符单位随字号折算，而 `[1]` 与 `[10]` 宽度差半个字，用空格时正文起点会
    左右浮动，前十条和十条以后就对不齐。课程论文按 ≤100 篇设计：两位编号 `[24]` 宽 21 pt，
    22 pt 的列留 1 pt 间隙，不多留空白；真出现三位数再单独把 `REF_HANG_PT` 调大。
    判据在 `scripts/ref_indent.py`；`postprocess_paper.py` 自动修，`verify_docx.py` 常开查，
    既有文档用 `python scripts/fix_ref_indent.py <docx> --check` 体检、去掉 `--check` 就地修。

### 0.1 路径与环境变量（本 skill 不写死任何机器路径）

所有外部路径一律从环境变量读，读不到再按「自检表」现场探测。**脚本里不许出现绝对路径**。

| 变量 | 含义 | 默认 / 兜底 |
|---|---|---|
| `PAPER_WORKSPACE` | 项目工作区根（论文、PPT、PDF 都在这儿） | 当前会话工作目录 `pwd` |
| `PAPER_TEMPLATE_DOCX` | 论文母版 `.docx` 绝对路径 | 空 → 走 S0 模板自检逐级探测 |
| `PAPER_PPT_TEMPLATE` | PPT 模板 `.pptx` 绝对路径 | 空 → 必须由用户放进工作区 |
| `ZOTERO_DATADIR` | Zotero 数据目录（含 `storage/`） | Zotero 默认 `~/Zotero`（Windows `%USERPROFILE%\Zotero`） |
| `PAPER_SKILL_ROOT` | 子 skill 搜索根，`;` 分隔多个路径 | `<本skill目录>/install/vendor` |
| `WATERMARKS_URL` | remove-ai-marks 服务地址 | `http://127.0.0.1:8765` |

`PAPER_SKILL_ROOT` 的解析顺序：**环境变量 → `<本skill目录>/install/vendor/` → 用户自己的 skills 目录**。
每个子 skill 的实际路径由 `install/check_deps.py` 探测并打印，不要猜。

### 0.2 首次使用先看安装向导

第一次用这个 skill，先读 `docs/INSTALL.md`（含 `docs/ZOTERO.md`、`docs/MCP.md`、`docs/SKILLS.md`），
把依赖、子 skill、MCP、Zotero 插件与引注样式装齐；`install/check_deps.py` 一条命令体检。
想直接交给 AI 配，把 `docs/AGENT-SETUP.md` §1 的 prompt 发给它。
**没装齐不要开工**——缺 Zotero 插件就出不了引注域，缺子 skill 就出不了 PPT。

## 1. 总流程

| 阶段 | 名称 | 必读 | 主要动作 | 出门门槛 |
|---|---|---|---|---|
| S0 | 接单 | `references/intake.md` | 先问做哪几样，再一次性问完规格，写 `paper-project.json` | 契约无空缺，用户回「开工」 |
| S1 | 检索 | `references/search.md` | Europe PMC / playwright 巡站 / DOI 反查，建候选池 | 篇数与年份达标，每篇有 PDF 或确定可下 |
| S2 | 证据 | `references/evidence.md` | 抽全文 → 精读 → 写证据摘要 + claims 台账 | 每条论断有 sourceId + 页码 |
| S3 | 大纲 | `references/outline.md` | 论证主线 → 一级/二级标题 + 字数分配 | 标题数、字数预估、每节证据对应；题名与各级标题过 `check_headings.py` |
| S4 | 写作 | `references/writing.md` | 写前读去 AI 味规约 → 初稿 → 洗稿 → 六类防御性写作＋AI 金句句式逐句清 | 字数达标、语言黑名单 0 命中、防御性写作（六类＋AI 金句句式）0 命中、段首短句 0 处、中文冒号 0 处、标题写法 0 命中、引注全为 `[@KEY]`、并列引注尽量少 |
| S5 | 引注排版 | `references/docx.md` | build → zcite → postprocess → verify | 域计数对齐、无 `[@` 残留、样式零直接格式 |
| S6 | 质检交付 | `references/qa.md` + `references/checklist.md` | `verify_docx --contract` + `check_figures` + `check_headings` + `lint_language` + `check_checklist` + `fix_ref_indent --check` + 渲染目检 + `paper_audit` | 0 阻塞，清单全绿，PDF 逐页看过 |
| S7 | PPT | `references/ppt.md` | 解析模板 → page_plan → 改 SVG → 导出 | lint 清零、quality gate 通过、SHA 重算 |

只做其中几样时，按 `paper-project.json.deliverables` 跳过不相干阶段；S0 永远是第一站。

## 2. S0 接单（本 skill 的入口卖点）

**第零步——MCP 七件套体检**（开局就做，**和下面问问题并行**，不许因此拖慢提问）：
看你的工具列表里有没有 `zotero__` `reference__` `academic__` `searchlight__` `playwright__` `cas-journal__` `markitdown-pdfimg__` 这七个前缀（`wps__` 可选，缺了不算）。
缺哪个立刻记下来。**这一步只查不装**，装在第三步（开工前）做。

一句话需求进来后，**不要立刻动手**，执行两步：

**第一步**——先确认要做哪几样（多选，这是唯一必须单列的问题）：

> 这次要做哪几样？（可多选）
> A 文献检索 + 下载 + 导入 Zotero　B 课程论文（Word）　C 汇报 PPT

**第二步**——把与所选交付物相关的规格**一次性全部问完**（不要分轮追问）。
每道题给 2–4 个带推荐标记的选项，并允许「都按推荐」。

两条**不能套默认值、必须用户点过头**的：
- **论文多少字**（契约 `requirements.minChars/maxChars`）
- **PPT 多少张**（契约 `templates.pptxSlides`）

契约里这两项还是空，就不许写正文、不许排 PPT；用户说「你看着办」也要先报一个数让他点头。

题目细节、条件跳过规则、默认值、以及答案到 `paper-project.json` 的映射：
**读 `references/intake.md`**。

**工作区不确认**：项目就开在**本次会话的当前工作目录**（`pwd`）里，直接往里建 `01_pdfs/` 等目录。
只有当 `pwd` 明显不是课程目录（比如是磁盘根或桌面、里面空空如也）时，才顺口问一句，绝不把它做成一道题。

**第二步之后、动手之前，必须做模板自检**（要论文和 PPT 时必须确认模板用谁的）：

```bash
python "$S/check_templates.py"        # 默认 --workspace .，课程根目录自动向上找
```

- 论文母版：**先让用户指定**。扫描只用来给用户当选项，不许因为"扫到一份"就替用户定了。
  按 `references/intake.md`「论文母版」的表发问，三个出口必须都给：
  ① 用扫到的那份（列绝对路径）· ② 我另给一个 `.docx` 路径 · ③ 先用 skill 内置的 `assets/模版_占位.docx` 跑通。
  **用户没指定就落到 ③**（内置占位母版；只读用，不回写，交付前提醒用户换成自己的）。
- PPT 模板：**没有全局默认，必须用户自己提供并已放进工作区**。扫到就确认「是不是这份」，
  扫不到就停下要模板——不许拿 `09_PPT/` 里的历史交付件或自造版式顶上。

问完立刻写契约，并打印一张「开工确认单」给用户复核（课程/主题/交付物/**模板**/篇数/字数/引注/PPT 张数），
用户回「开工」或「都行」才进入 S1；进入 S1 前先按 `references/checklist.md` 生成 `qa/checklist.md`。

**第三步——MCP 七件套补装（开工前必须完成，铁律 11）**

1. 按第零步记下的缺项，照 **`references/mcp-setup.md`** 装：
   `zotero` / `reference` / `academic` / `searchlight` / `playwright` / `cas-journal` / `markitdown-pdfimg`，
   一个一个装，**装一个注册一个验一个**（注册片段在 §4.1，验证调用在 §4.2）。
2. 七个都通 → 打印一行「MCP 七件套就位（wps 未装，不影响）」，可以开工。
3. 有装不上的 → **先告诉用户**（照 `references/mcp-setup.md` §5 的格式：哪个、为什么、哪一段降级、下一步怎么办），
   用户知情后再决定带降级开工还是先解决。
   **没通知用户就开工 = 违反铁律 11。**

## 3. 目录规范

在课程目录下建项目目录，固定编号，别堆在根目录：

```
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

交付物放 `07_课程论文/` 与 `09_PPT/`，过程文件不进根目录。

## 4. 前置依赖自检（S0 结束时跑一次）

| 依赖 | 检查 | 不满足时 |
|---|---|---|
| **MCP 七件套** | 工具列表里有没有 `zotero__` `reference__` `academic__` `searchlight__` `playwright__` `cas-journal__` `markitdown-pdfimg__`（`wps__` 可选） | **当场装**（`references/mcp-setup.md`），装不上就按该页 §5 如实报告并标降级 |
| Zotero 客户端 | `curl -s -H "Zotero-API-Version: 3" http://127.0.0.1:23119/api/users/0/items/top?limit=1` | 提示用户启动 Zotero（用自定义数据目录时启动参数加 `-datadir "<ZOTERO_DATADIR>"`）；**不要用浏览器访问 23119** |
| node | `node -v` | `zcite_docx.py` 无法跑，提示安装 |
| LibreOffice Kit | `<DSH>/.../libreoffice-kit/lib/cli.js` 可执行 | 退回 WPS COM 或 Chrome headless |
| msedge | 任务管理器无 `msedge.exe` | 用 `ref-downloader` / PMC PoW 下载前必须先杀掉，否则抢 profile |
| remove-ai-marks 服务 | `curl -s "$WATERMARKS_URL/health"`（默认 `http://127.0.0.1:8765`） | 不可达就**跳过**该步并如实告知，不许本地兜底 |

## 5. 各阶段去哪看

- **写作与交付风格总账（优先级最高，先读）：`references/user-requirements.md`**
- **MCP 七件套体检与补装（开工前必做）：`references/mcp-setup.md`**
- **把配置交给 AI 做（含 MCP/skill/Zotero 插件的一键约定）：`docs/AGENT-SETUP.md`**
- 检索与下载：`references/search.md`
- 全文抽取与证据台账：`references/evidence.md`
- Zotero 导入与核验：`references/zotero.md`
- 大纲写法：`references/outline.md`
- 正文语言规范（去 AI 味 / 防御性写作 / 图注）：`references/writing.md`
- Word 样式与构建链：`references/docx.md`
- PPT 全流程：`references/ppt.md`
- 交付前检查清单：`references/qa.md`
- 图文与引文语义复核提示词：`references/review-prompts.md`
- 执行清单（生成、勾选、校验）：`references/checklist.md`
- 出问题先查：`references/pitfalls.md`（按症状索引）
- 脚本：`scripts/`（check_templates / build_paper / zcite 调用见 docx.md / postprocess_paper / extract_pdf / count_chars / lint_language / verify_docx / check_headings / heading_rules / fix_ref_indent / ref_indent / check_figures / check_checklist / render_pdf / deck_fill）
- 契约模板：`assets/paper-project.template.json`
- 引注样式（CSL）：`assets/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl`（CC BY-SA 3.0，见 `docs/ZOTERO.md`）
- 安装与体检：`docs/INSTALL.md`、`docs/ZOTERO.md`、`docs/MCP.md`、`docs/SKILLS.md`、`install/check_deps.py`

## 6. 与其它 skill 的关系

| 子 skill | 何时调用 | 注意 |
|---|---|---|
| `magpie-skills` | 开场读索引，确认有没有更合适的工具 | 唯一进 available_skills 的入口 |
| `zotero-word-cite` | S5 生成 Zotero 域 | `fetch_items()` 硬编码 `limit=100`，超 100 条会「找不到」 |
| `docx-style-retypeset` | S5 样式核验/重排 | 输出新文件、源文件不动；不改页面设置 |
| `humanize-paper` | S4 写前（重建论证） | 管论证结构，不管措辞 |
| `clean-user-facing-text` | S4 洗措辞 | 先测分，`density_tier=high` 才动笔 |
| `remove-ai-marks` | S6 交付前 | 服务不可达必须停；**不覆盖 pptx** |
| `ppt-master-skill` | S7 出片 | name 是 `ppt-master`；入口目录按 `$PAPER_SKILL_ROOT` 解析（见 6.1），上游 MIT 授权，需单独安装 |
| `editable-research-ppt` | S7 兜底 | 仅当 ppt-master 不可用 |
| `mcp-call-recipes` | MCP 参数拿不准 | 参数必须嵌 `arguments` |
| `chem-formula-format` | 有化学式 | 改 `w:vertAlign` |

**不要用**：`impeccable`（前端 UI 设计，与去 AI 味无关）、`openfic-deslop`（只适用小说）、
`gpt-researcher`（其 gptr MCP 已移除，资产过期）。

### 6.1 子 skill 到底怎么「加载」（2026-11 实测，必须照做）

`skill` 工具**只能加载本会话 available_skills 里列出的 skill**。`ppt-master-skill`、`zotero-word-cite`
这类 `disable-model-invocation: true` 的入口直接调用会失败：

```
skill("ppt-master-skill")  →  Error: skill "ppt-master-skill" is not available for model invocation
```

所以本流水线的正确姿势是**读文件 + 跑它的脚本**，不是调 `skill`：

| 要用的子 skill | 读这个文件 | 跑这些脚本 |
|---|---|---|
| ppt-master | `$PAPER_SKILL_ROOT/ppt-master-skill/SKILL.md` → `workflows/routing.md` → `workflows/edit-native-pptx.md` | 同目录 `scripts/` |
| zotero-word-cite | `$PAPER_SKILL_ROOT/zotero-word-cite/SKILL.md` | `scripts/zcite_docx.py` |
| docx-style-retypeset | `$PAPER_SKILL_ROOT/docx-style-retypeset/SKILL.md` | `scripts/retypeset.py verify` |

先 `ls` 确认路径存在再读；路径随安装方式变化，不要硬编码到脚本里，统一由 `SKILL_DIR` 变量传入。
`ppt-master` 的强制顺序：读 SKILL.md → `python "${SKILL_DIR}/scripts/attribution_guard.py"`（非 0 立即停，
不许绕过）→ `routing.md` → 选**唯一**一条路由 → 只读该路由的文档。

**MCP 与 skill 的分工**：MCP 只做「触达」（检索、下载、读 PDF、写 Zotero、导 PDF）；结构性工作
（建页、套样式、算质检）由本 skill 的 `scripts/` 和子 skill 的脚本完成。不要指望 MCP 一步出成品。

## 7. 验收清单（浓缩版，详细见 `references/qa.md`）

清单：`scripts/check_checklist.py` 全绿。
论文：域计数对齐 / 无 `[@` 残留 / 样式零直接格式 / 汉字数达标 / 标题配额与图号过脚本 / 题名与各级标题简短且学术化（`check_headings.py` 0 命中）/ 参考文献悬挂对齐（固定磅 + 制表符）/ 图注≤15字且无来源 / 图注引注为上标 Zotero 域且一处一篇 / 图文引文语义复核无 RED / PDF 逐页目检 / SHA 已重算。
PPT：lint 清零 / quality gate 通过 / 页数 = 用户确认的张数 / 字体英文族名 / 配色与模板一致 / 同类页版式统一 / 页内尽量无小标题、简短连贯段落优先 / 必要小标题与列表有理由 / 源文案与最终 PPTX 文字防御性写作（六类＋AI 金句句式）0 处且真实边界保留 / 每页字数不溢出 / SHA 已重算。
两样都要：交付说明写明每个文件的路径、性质、字节数；临时目录已清理；旧稿已归档。
