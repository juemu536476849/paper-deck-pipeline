# 依赖清单与授权

> 分发前请通读 §3「需要注意授权的两项」和 §4「分发前自查」。

---

## 1. 运行时软件（用户自行安装，不随包分发）

| 软件 | 必需 | 版本 | 授权 | 用途 |
|---|---|---|---|---|
| Python | ✅ | ≥ 3.8（`searchlight-mcp` 要 ≥ 3.10） | PSF | 全部脚本 |
| Node.js | ✅ | ≥ 18 | MIT | `zcite_docx.py`（citeproc-js） |
| Zotero | ✅ | 7+ | AGPL-3.0 | 引注引擎 + 文献库 |
| Microsoft Edge | 🟡 | 任意 | MIT | `ref-downloader` 复用 profile 下载 PDF |
| LibreOffice | 🟡 | 7+ | MPL-2.0 | 导出 PDF；缺失时退回 WPS COM / Chrome headless |
| 中文字体 | ✅ | — | 各自版权 | SimSun / SimHei / Times New Roman（**不随包分发**） |

---

## 2. Python 包

| 包 | 必需 | 版本 | 授权 | 用途 |
|---|---|---|---|---|
| `python-docx` | ✅ | ≥ 0.8.11 | MIT | 生成/改写 Word |
| `lxml` | 🟡 | ≥ 4.6 | BSD-3-Clause | Word 样式重排 |
| `PyMuPDF` | 🟡 | ≥ 1.23 | **AGPL-3.0 或商业** ⚠️ | 抽 PDF 全文、渲染页图 |
| `python-pptx` | 🟡 | ≥ 0.6.21 | MIT | 读 PPT 模板页数与比例 |

`pip install -r install/requirements.txt` 一次装齐。

---

## 3. 需要注意授权的两项

### 3.1 PyMuPDF（AGPL-3.0）⚠️

`scripts/extract_pdf.py`、`scripts/render_pdf.py` 依赖 PyMuPDF，它是 **AGPL-3.0**（或付费商业许可）。

- **个人 / 学术 / 教学 / 非闭源**：没问题，随包分发脚本即可。
- **闭源商业分发**：AGPL 会传染。**换成 `pypdf` 或 `pdfplumber`**（均为 MIT/BSD），
  只需替换这两个脚本的 PDF 读写部分，上层接口不变。

### 3.2 citeproc-js（CPAL-1.0 或 AGPL-3.0 双许可）⚠️

内嵌在 `install/vendor/zotero-word-cite/assets/citeproc_commonjs.js`（970 KB，© 2009–2019 Frank Bennett）。

它是**双许可**：你可以选 **CPAL-1.0**（类 BSD，宽松）或 **AGPL-3.0**（传染）。
选 CPAL 时需在分发物里保留原文件的版权与许可声明（文件头部已自带，本包原样保留）。

- **个人 / 学术 / 开源**：选 CPAL 即可。
- **闭源商业分发**：选 AGPL 会要求你的整体程序开源；此时要么改用其他引注引擎，
  要么购买 PyMuPDF 那样的商业许可。

### 3.3 引注样式 CSL（CC BY-SA 3.0）⚠️

`assets/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl`

| 项 | 值 |
|---|---|
| 标题 | GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI） |
| 作者 | 牛耕田（贡献者：韩小土、Zeping Lee） |
| 授权 | **CC BY-SA 3.0** |
| 来源 | <https://zotero-chinese.com/styles/> |
| styleID | `https://zotero-chinese.com/styles/GB-T-7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）` |

CC BY-SA 的要求：**署名 + 相同方式共享**。本仓库在 `THIRD_PARTY_NOTICES.md` 中署名，
并把该 CSL **原样**分发（未修改）。若你修改了它，需按 CC BY-SA 以相同许可发布修改版。

### 3.4 内嵌的 8 个子 skill

`install/vendor/` 的 8 个子 skill 分两类，授权不同：

- **本项目原创（Apache-2.0）**：`zotero-word-cite`、`docx-style-retypeset`、`chem-formula-format`、`mcp-call-recipes`。
  目录下的 `LICENSE` 是本仓库 Apache-2.0 的副本。
- **改编自上游 MIT 项目**：`humanize-paper`（[SyntaxSmith/humanize-paper](https://github.com/SyntaxSmith/humanize-paper)）、
  `clean-user-facing-text` 与 `remove-ai-marks`（[guillaumemeyer/watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover)）、
  `ref-downloader`（[ltczding-gif/ref-downloader](https://github.com/ltczding-gif/ref-downloader)）。
  目录下保留**上游 MIT 原文**（`LICENSE`）与 `NOTICE.md`，**不受 Apache-2.0 覆盖**。

逐条来源、改动与文件级比对见根目录 `THIRD_PARTY_NOTICES.md` §3。

`zotero-word-cite` 内含的第三方文件（citeproc-js）见 §3.2，同样不由 Apache-2.0 覆盖。

---

## 4. MCP 服务器（用户自行安装，skill 运行时缺了会现场补装）

| 服务器 | 授权 | 备注 |
|---|---|---|
| `pyzotero`（zotero） | MIT | PyPI `pyzotero`，入口 `pyzotero-mcp`；**不要用 `mcp-zotero`**（0.3.0 与 mcp 2.x 不兼容，见 `docs/MCP.md` §3.1） |
| `ReferenceMCP`（reference） | 见上游仓库 | [eduardofarina/ReferenceMCP](https://github.com/eduardofarina/ReferenceMCP) |
| `academic-mcp` | 见上游仓库 | [heisenbear-rebirth/academic-mcp](https://github.com/heisenbear-rebirth/academic-mcp) |
| `cas-journal-mcp` | 见上游仓库 | [Cuberskyleaf/cas-journal-mcp](https://github.com/Cuberskyleaf/cas-journal-mcp) |
| `searchlight-mcp` | MIT | [McKenzieIT/smart-web-search](https://github.com/McKenzieIT/smart-web-search) |
| `@playwright/mcp` | Apache-2.0 | Microsoft 官方 |
| `markitdown-mcp` | MIT | PDF → Markdown |
| `wps-mcp` | 见上游仓库 | 需要本机装 WPS |

前五个（`zotero` / `reference` / `academic` / `searchlight` / `playwright`）是本 skill 的**硬依赖**：
agent 读到 skill 会先体检，缺的本轮当场装（配方见 `references/mcp-setup.md`）。

---

## 5. 上游 skill（用户自行安装，不随包分发）

| skill | 体积 | 授权 | 说明 |
|---|---|---|---|
| `ppt-master-skill` | ~83 MB | MIT | 上游 MIT 项目，**要做 PPT 必须装** |
| `editable-research-ppt` | ~217 MB | MIT + Noto CJK (OFL) | `ppt-master` 的兜底 |

---

## 6. 分发前自查

- [ ] 根目录 `LICENSE`（本仓库）与每个内嵌子 skill 目录的 `LICENSE` 都在
- [ ] `THIRD_PARTY_NOTICES.md` 里 CSL 的署名写全（作者、许可、来源链接）
- [ ] `THIRD_PARTY_NOTICES.md` 里 citeproc-js 的双许可写明，且 `citeproc_commonjs.js` 头部声明**原样保留**
- [ ] `assets/模版_占位.docx` 是**自建**的占位模板（不含任何学校/他人母版内容）——若换成真母版，**必须删掉**
- [ ] 未分发：学校母版 `.docx`、中文字体文件、`~/.dsh` / `~/.codex` 下的本机路径
- [ ] 未分发：本机文献 PDF、Zotero 导出数据、真实课程项目目录
- [ ] 全文搜过一遍：写死的盘符路径、用户名、绝对家目录、会话 id（用 `tools/audit_paths.py` 扫，命中必须为 0）；`127.0.0.1:23119` 保留，Zotero 端口是固定的
- [ ] 若要闭源商用：已把 PyMuPDF 换掉，且已处理 citeproc-js 的双许可
