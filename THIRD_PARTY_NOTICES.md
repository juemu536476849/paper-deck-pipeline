# 第三方组件与素材声明

本仓库（`paper-deck-pipeline`）以 **Apache License 2.0** 发布。
本文件登记随包分发的**第三方组件与素材**，以及它们的授权与要求。

> 分发、fork 或二次发布前，请逐条核对下表的"要求"列。

---

## 1. 引注样式文件（CSL）

| 项 | 内容 |
|---|---|
| 文件 | `paper-deck-pipeline/assets/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl`（另有一份同名副本在 `install/vendor/zotero-word-cite/assets/styles/`） |
| 标题 | GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI） |
| 作者 | 牛耕田 |
| 贡献者 | 韩小土、Zeping Lee |
| 授权 | **CC BY-SA 3.0**（Creative Commons Attribution-ShareAlike 3.0 Unported） |
| 来源 | <https://zotero-chinese.com/styles/> |
| styleID | `https://zotero-chinese.com/styles/GB-T-7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）` |
| 修改情况 | **未修改**，原样分发 |
| 要求 | **署名**（作者/来源如上）+ **相同方式共享**：若你修改了该 CSL，须以 CC BY-SA 3.0 或兼容许可发布修改版 |

---

## 2. citeproc-js

| 项 | 内容 |
|---|---|
| 文件 | `paper-deck-pipeline/install/vendor/zotero-word-cite/assets/citeproc_commonjs.js`（970 KB） |
| 作者 | © 2009–2019 Frank Bennett |
| 授权 | **CPAL-1.0 或 AGPL-3.0 双许可**（由使用者二选一） |
| 要求 | 选 CPAL-1.0 时须保留原文件的版权与许可声明——**本仓库原样保留了该声明，未经修改**。选 AGPL-3.0 时受 AGPL 传染条款约束 |

---

## 3. 内嵌的子 skill（8 个，两类来源）

`install/vendor/` 下的 8 个子 skill 来源不同，**授权必须分开看**：4 个由本项目作者原创（Apache-2.0），
4 个改编自上游公开 MIT 项目（沿上游 MIT，附来源与改动）。

### 3.1 原创（Apache-2.0）

| 名称 | 用途 |
|---|---|
| `zotero-word-cite` | 在 Word 里把 `[@条目键]` 就地换成 Zotero 引注域（GB/T 7714—2015） |
| `docx-style-retypeset` | 按固定样式集重排 Word 论文 |
| `chem-formula-format` | Word 里化学式上下标排版 |
| `mcp-call-recipes` | MCP 调用参数速查与排错手册（magpie hub 专用） |

这 4 个目录下的 `LICENSE` 是本仓库 Apache-2.0 的副本。

### 3.2 改编自上游 MIT 项目（版权归上游，不在 Apache-2.0 覆盖范围内）

| 名称 | 上游仓库 | 上游许可与版权 | 本地改动 | 逐文件比对 |
|---|---|---|---|---|
| `humanize-paper` | [SyntaxSmith/humanize-paper](https://github.com/SyntaxSmith/humanize-paper) | MIT © 2026 Zhongyao Wang | 未改内容 | 13/13 文件逐字节一致 |
| `clean-user-facing-text` | [guillaumemeyer/watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover)（`skills/clean-user-facing-text/`） | MIT © 2026 Guillaume Meyer and contributors | 仅行尾改为 CRLF | 10/10 文件正文等价 |
| `remove-ai-marks` | 同上仓库（`skills/remove-ai-marks/`） | MIT © 2026 Guillaume Meyer and contributors | 仅行尾改为 CRLF | 7/7 文件正文等价 |
| `ref-downloader` | [ltczding-gif/ref-downloader](https://github.com/ltczding-gif/ref-downloader)（`skills/ref-downloader/`） | MIT © 2026 ref-downloader contributors | 新增 `detect_zotero_db()` 自动探测 `zotero.sqlite`；改写 `config.example.toml` 路径示例 | 6/8 文件逐字节一致 |

MIT 的义务是**保留版权声明与许可全文**。因此这 4 个目录里放的是**上游 MIT 原文**（`LICENSE`），
另加一份 `NOTICE.md` 记录来源、上游路径与本地改动。分发或二次修改时，这两份文件都不得删除，
也不得把它们替换成本仓库的 Apache-2.0。

---

## 4. Python 运行时依赖（不随包分发，由用户自行安装）

| 包 | 授权 | 备注 |
|---|---|---|
| `python-docx` | MIT | |
| `lxml` | BSD-3-Clause | |
| `PyMuPDF` | **AGPL-3.0 或商业许可** | ⚠️ 闭源商业分发请替换，见 `docs/DEPENDENCIES.md` §3.1 |
| `python-pptx` | MIT | |

---

## 5. 上游 skill（不随包分发，由用户自行安装）

| 名称 | 授权 | 来源 |
|---|---|---|
| `ppt-master-skill` | MIT | 上游 MIT 项目，**要做 PPT 必须单独安装** |
| `editable-research-ppt` | MIT + Noto CJK (SIL OFL 1.1) | 上游项目，体积大，仅作兜底 |

---

## 6. 外部软件与 MCP 服务器（不随包分发）

Zotero（AGPL-3.0）、Node.js（MIT）、LibreOffice（MPL-2.0）、
`mcp-zotero`（MIT）、`searchlight-mcp`（MIT）、`@playwright/mcp`（Apache-2.0）、
`ReferenceMCP` / `academic-mcp` / `cas-journal-mcp` / `markitdown-mcp` / `wps-mcp`（各自上游仓库许可）。

详见 `paper-deck-pipeline/docs/DEPENDENCIES.md` 与 `paper-deck-pipeline/docs/MCP.md`。

---

## 7. 未随包分发的内容（声明）

以下内容**刻意不包含**在本仓库中，使用者需自行准备：

- 任何学校 / 机构的课程论文母版 `.docx`（本包只有自建的 `assets/模版_占位.docx` 占位样例）
- 中文字体文件（SimSun / SimHei / Times New Roman）
- 任何真实文献 PDF、Zotero 库导出数据、真实课程项目目录与交付件
- 任何本机路径、账号、密钥、代理配置

---

## 8. 字体与素材说明

本仓库**未分发任何字体文件**。文中出现的宋体/黑体/Times New Roman 仅为**运行环境的字体要求说明**，
相关字体版权归属各自权利人（SimSun/SimHei 归中易电子，Times New Roman 归 Monotype）。
