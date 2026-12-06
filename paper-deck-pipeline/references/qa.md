# S6 交付前检查清单

不跑完这张表不许说「完成了」。

## 0. 先查模板对得上不对得上（论文 + PPT）

| # | 检查 | 方法 | 判据 |
|---|---|---|---|
| T1 | 论文母版来源 | 读 `paper-project.json.templates.docx` | 非空，且与确认单一致；默认应是课程根目录 `模版.docx` |
| T2 | 论文母版未被改动 | `sha256sum` 与原件比对 | 原件未动；宋体化副本另存为 `05_tools/模版_宋体.docx` |
| T3 | PPT 模板已在工作区 | `check_templates.py` | 扫得到，且 `templates.pptxConfirmedByUser=true` |
| T4 | PPT 版式真的来自模板 | 打开 pptx 看母版/主题名 | 母版名与模板一致；不是自造版式 |
| T5 | 无模板时的说明 | 交付说明 | 明确写「未使用用户模板（用户选择）」 |

## A. 论文（docx）

| # | 检查 | 命令/方法 | 通过判据 |
|---|---|---|---|
| A1 | 域计数 | 读 `word/document.xml` | `CSL_CITATION` 数 = 引注处数；`CSL_BIBLIOGRAPHY` = 1 |
| A2 | field 完整性 | 同上 | `fldCharType="begin"` = `separate` = `end` |
| A3 | 无残留标记 | 同上 | `"[@"` 计数 = 0 |
| A4 | id 非零 | `grep -o '"id":[0-9]*'` | 没有 `"id":0` |
| A5 | 样式分布 | `Counter(p.style.name)` | 无空样式段落 |
| A6 | 样式一致 | `retypeset.py verify` | 全 OK，零直接格式 |
| A7 | 字数 | `scripts/count_chars.py` | 在**用户确认的目标** ±15%（实测接受 1500→1675；±10% 过严，只报不拦）。目标必须来自契约，不是默认值 |
| A8 | 标题配额与写法 | `scripts/verify_docx.py --contract 03_研究设计/paper-project.json` | 一级 ≤ maxMajor；二级/三级每级 ≤ maxMinor（无小标题档填 0）；无四级标题；「标题简短且学术化」一项须 PASS |
| A9 | 语言 | `scripts/lint_language.py --strict` | ERROR 0 命中；六类防御性写作 0 命中、段首短句 0 处、中文冒号 0 处；WARN 逐条改完 |
| A10 | 图注 | `scripts/verify_docx.py` + `scripts/check_figures.py` | 每条 ≤15 字、无「来源」；图号连续唯一；每张图正文至少引用一次；引用编号均存在；图注引注须为 Zotero 上标域、一处只引一篇 |
| A11 | 图数/图文一致 | `scripts/check_figures.py --md … --docx …` | docx 图注数 = 图片数 = 源稿 `![` 数；三方编号集合一致 |
| A12 | 渲染 | `scripts/render_pdf.py` | 逐页看过，无缺字体、无表格断行、无空页 |
| A13 | PDF | 已导出 | 页数合理，中文字体正常 |
| A14 | 台账 | `check_figures.py --ledger` + `paper_audit` | 台账逐条对上图号、sourceId/origin 非空、图片路径存在；paper_audit blocking = 0 |
| A15 | SHA | `sha256sum` | 已写进交付说明 |
| A16 | MCP 七件套 | 工具列表 / `install/check_deps.py` | `zotero` `reference` `academic` `searchlight` `playwright` `cas-journal` `markitdown-pdfimg` 七个都在位（`wps` 可选）；确有缺失的，交付说明里已写明降级范围 |
| A17 | 图文/引文语义复核 | `references/review-prompts.md`（P1/P2） | 图片逐张「是否支撑」、文献逐条「是否支持该句」均有结论，无 RED；核验层级写进交付说明 |
| A18 | 并列引注 | `scripts/verify_docx.py` 的 WARN + 逐处判读 | 正文一处引多篇处数须逐处说明为何不能拆成两句；能拆未拆记为 AMBER；图注一律一处一篇 |
| A19 | 并引格式 | `scripts/lint_language.py` + `scripts/verify_docx.py` | 两篇并引是一个标记 `[@A; @B]`，渲染成 `[1,2]`；出现相邻的 `[@A][@B]` 或 `[1][2]` 不合格 |
| A20 | 执行清单 | `scripts/check_checklist.py` | 必做行齐全、无未完成、跳过有理由、完成有证据；契约变更后清单已重生 |
| A21 | 标题简短且学术化 | `scripts/check_headings.py`（大纲 / 源稿 / docx）+ `verify_docx.py` 的「标题简短且学术化」 | 题名 ≤15（硬 20）、一至三级小标题统一 ≤11（15）汉字；无口语词、无第二人称、无问号感叹号、无冒号分号与句末句号、无「本文将…」导航句；非 0 不得交付 |
| A22 | 参考文献悬挂对齐 | `scripts/fix_ref_indent.py --check` + `verify_docx.py` 的「参考文献悬挂对齐」 | 左缩进=悬挂=22pt（两位编号 21pt，留 1pt 间隙）、制表位同位置、`[n]` 后是制表符、样式与条目都不得残留 `hangingChars`/`leftChars`；模板与成品都过，非 0 不得交付 |

## B. PPT（pptx）

| # | 检查 | 判据 |
|---|---|---|
| B1 | 页数 | ≥ 契约张数 |
| B2 | 结构 | 有封面/目录/章节页/参考文献页 |
| B3 | 字体族名 | `a:ea` / `a:latin` 全是英文族名，无「黑体」「宋体」中文字面 |
| B4 | 字号 | 小标题 24–26、正文 18–22 |
| B5 | 行距 | `tspan dy` = 1.5 × 字号 |
| B6 | 配色 | 与模板自带色系一致；用户要求改色时才按改色方案验收 |
| B7 | 溢出 | `svg_lint` 六类清零；`audit_pdf` 四判据通过 |
| B8 | 图片 | 无 AI 渲染图 / 无卡通符号 / 每页文字不压图 |
| B9 | 可编辑 | 打开 pptx 能选中并改文字（不是整页图片） |
| B10 | SHA | 重算并写进交付说明 |
| B11 | 目录页 + 小标题页 | 两样都在（用户点名要的） |
| B12 | 信息密度 | 每页没有「塞太多小模块」；无上下挤压 |
| B13 | 副标题 | 只在同页 ≥2 个时保留 |
| B14 | 文献行格式 | 一行完整：`题名. 期刊, 年. DOI` |
| B15 | 插图字号 | 插图/图注内字号不小于五号 |
| B16 | 不关机 | 全程没有任何关机命令被执行 |

## C. 交付物

| # | 检查 |
|---|---|
| C1 | `paper-project.json` 的 `deliverables` 全部存在 |
| C2 | 交付目录只有成品与说明，过程文件在 `.tmp_*` 或 `99_归档_旧稿/` |
| C3 | `交付说明.md` 写明：每个文件的路径、性质（成品/源稿/证据/脚本）、字节数、SHA256 |
| C4 | 临时目录已清理（`.tmp_*`、预览 PNG、中间 docx） |
| C5 | 旧稿已进 `99_归档_旧稿/`，未删除 |
| C6 | 工作区根目录没有被塞入过程文件 |
| C7 | 所有「已完成」都能指出对应文件或工具返回，没有编造 |

## D. 收尾话术

交付时按这个结构说：

1. 交付了什么（路径 + 一句话说明）
2. 关键约束怎么满足的（字数/篇数/引注/图注/样式/页数）
3. 质检做了什么（列检查项与结果）
4. 已知限制（哪篇文献没拿到全文、哪张图分辨率不够、哪条 claims 证据较弱）
5. 怎么改（改哪一个文件、跑哪一条命令）

**不要**说「完美」「全部达标」这类无证据的形容词。

## E. 常见漏检

- 忘了查 `[@` 残留 → 正文里露出原始标记
- 忘了查 `id:0` → 文献表编号乱或为空
- 忘了重算 SHA → 交付说明与文件对不上
- 忘了删 `.tmp_*` → 工作区膨胀
- 只看了 PDF 首页 → 后面几页表跨页断行没发现
- PPT 只看了导出 PNG 没看 SVG lint → 文字压线
- 图号跳号/重号没查 → `check_figures.py` 会报缺号与重号
- 文献表里有、正文从没引，或正文引了、表里没有 → P2 的双向比对
- 只核了图注字数，没核图是否支撑所在段落的论断 → P1 第 3 项
