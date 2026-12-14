# 执行清单（由 S0 契约生成，逐步勾选）

> 生成规则与执行纪律见 `references/checklist.md`。
> 状态只用四种：⬜ 未开始、🔄 进行中、✅ 完成、⏭ 跳过（必须在「证据/理由」列写理由，且经用户同意）。
> 一次只推进第一个非 ✅ 的必做项；先做后勾；不得批量勾选。
> 契约（`paper-project.json`）变更后重生成本清单，把受影响条目标为作废并说明。

| 编号 | 阶段 | 动作 | 产出 | 检查方式 | 通过判据 | 状态 | 证据/理由 |
|---|---|---|---|---|---|---|---|
| C01 | S0 | 接单问卷与契约 | paper-project.json | 人工核对字段 | 课程/交付物/模板/篇数/字数/引注/PPT 张数都已确认且无空值 | ⬜ | |
| C02 | S0 | 生成执行清单 | qa/checklist.md | 读本文件 + 契约 | 编号齐全，条件项与契约一致 | ⬜ | |
| C03 | S1 | 文献检索与筛选 | paper-project.json 的 sources | reference / academic 查询 | 篇数、年份、研究型占比达标 | ⬜ | |
| C04 | S1 | PDF 下载与归档 | 01_pdfs/ | 下载后逐篇打开校验 | 每篇 PDF 可读、命名规范 | ⬜ | |
| C05 | S2 | 全文抽取与精读台账 | 02_markdown/ + sources.readLevel | `scripts/extract_pdf.py` | 读过的标 fulltext，论断能指到页码 | ⬜ | |
| C06 | S3 | 证据台账 | paper-project.json 的 claims / figures | 人工核对 | 每个关键论断都有 sourceIds，图有来源 | ⬜ | |
| C07 | S4 | 课程论文大纲 | 03_outline/ | 人工 + 契约 + `scripts/check_headings.py` | 标题层级与配额符合契约；题名与各级标题过 `check_headings.py`（0 命中） | ⬜ | |
| C08 | S4 | 正文 | 07_课程论文/源稿.md | `scripts/count_chars.py` + `scripts/lint_language.py` | 字数在区间内、防御性写作（六类＋AI 金句句式）零命中、标题写法零命中 | ⬜ | |
| C09 | S4 | 配图与图注（条件：requireFigures） | 08_论文插图/ | `scripts/check_figures.py` | 图号连续唯一、每图被正文引用、图注 ≤15 字 | ⬜ | |
| C10 | S5 | Zotero 导入与落域 | 07_课程论文/定稿.docx | `zcite_docx.py` | CITATION 与引注处数一致、无 `[@` 残留 | ⬜ | |
| C11 | S5 | 引注校验 | — | `scripts/verify_docx.py` 的引注项 | 上标方括号、图注一处一篇、并引 `[x,x]` | ⬜ | |
| C12 | S6 | 构建 docx | 07_课程论文/定稿.docx | `scripts/build_paper.py` + `scripts/postprocess_paper.py` | 生成成功、样式零直接格式 | ⬜ | |
| C13 | S6 | 结构体检 | — | `scripts/verify_docx.py --contract` | 0 FAIL（图号、标题配额、标题简短且学术化、参考文献悬挂对齐、域结构） | ⬜ | |
| C14 | S6 | 图片体检 | — | `scripts/check_figures.py --ledger` | 0 FAIL（引用、图注、台账一致） | ⬜ | |
| C15 | S6 | 语言体检 | — | `scripts/lint_language.py` | 0 ERROR | ⬜ | |
| C16 | S6 | 渲染 PDF 并逐页目检 | 07_课程论文/定稿.pdf | `scripts/render_pdf.py` | 逐页看过，版式与图注正常 | ⬜ | |
| C17 | S6 | 交付审计 | — | `paper_audit` | 0 阻塞、需核验项已说明 | ⬜ | |
| C18 | S7 | 收尾 | — | 人工 | 临时目录已清、旧稿归档、SHA 已重算 | ⬜ | |
| C19 | S7 | 汇报 PPT（条件：requireSlides） | 09_PPT/ | 子 skill ppt-master 的 lint + 全套缩略图比对 + 源文案/最终 PPTX 文本逐句复核 | 页数 = 确认张数、配色随模板、lint 清零；同类页版式统一，页内尽量无小标题，短段落优先于简单要点堆叠；必要小标题/列表有理由；防御性写作（六类＋AI 金句句式）0 处且保留真实边界条件 | ⬜ | |
