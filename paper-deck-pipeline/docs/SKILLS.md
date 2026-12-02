# 子 skill：谁干什么、怎么装

## 0. 分工原则

`paper-deck-pipeline` 是**编排层**：它不重复实现排版引擎、引注引擎、PPT 引擎，
只决定 **何时读哪个子 skill、跑哪个脚本、过哪道门槛**。
真正干活的活儿在子 skill 和 MCP 里。

```
用户一句话
   │
   ├─ paper-deck-pipeline（编排：S0→S7，判断与门槛）
   │     ├─ MCP（触达：检索 / 下载 / 读 PDF / 写 Zotero / 导 PDF）
   │     ├─ scripts/（结构化加工：建页 / 套样式 / 算质检）
   │     └─ 子 skill（专业引擎：引注域 / 样式重排 / 去 AI 味 / PPT）
   │
   └─ 交付：.docx + .pdf + .pptx + 证据台账
```

---

## 1. 随包内嵌的 8 个（`install.py` 自动装）

装完就在 `<skills>/<name>/`，同时保留一份在 `<skill>/install/vendor/<name>/`。

| 子 skill | 何时调用 | 输入 | 输出 | 门槛 |
|---|---|---|---|---|
| `zotero-word-cite` | S5 | 已排好版的 `.docx` + 正文里的 `[@KEY]` | 就地替换成 Zotero 引注域 + 参考文献表 | 域计数与 `[@` 数对齐 |
| `docx-style-retypeset` | S5 | `.docx` + 母版 | 按母版样式集重排后的 `.docx`（**输出新文件，源文件不动**） | 样式零直接格式；不改页面设置 |
| `humanize-paper` | S4（写前） | 提纲 + 论点 | 重建后的论证结构 | 管论证结构，不管措辞 |
| `clean-user-facing-text` | S4（洗措辞） | 稿件 | 清洗后的稿件 | 先测分，`density_tier=high` 才动笔 |
| `mcp-call-recipes` | 任何 MCP 调用前 | — | 参数速查 + 排错手册 | 参数必须嵌 `arguments` |
| `chem-formula-format` | 有化学式时 | `.docx` | 上下标修正（CO₂、NO₃⁻） | 只改 `w:vertAlign` |
| `ref-downloader` | S1（补 PDF） | DOI / 题名 | PDF 文件 | 需要 Edge + Python |
| `remove-ai-marks` | S6（交付前） | 稿件 | 去 AI 痕后稿件 | 服务不可达必须停；**不覆盖 pptx** |

> `remove-ai-marks` 是个**薄客户端**，真正的服务要另外起（默认 `http://127.0.0.1:8765`）。
> 服务不可达时该步**跳过并如实告知**，不许本地兜底伪造结果。

---

## 2. 需要单独装的 2 个（体积大，独立授权）

这两个没内嵌在包里——加起来 300 MB 出头，而且是上游作者的成果，不该塞进本仓库。

| 子 skill | 体积 | 上游 | 授权 | 什么时候必须装 |
|---|---|---|---|---|
| `ppt-master-skill` | ~83 MB | 上游 MIT 项目（`Hugo He`） | MIT | **要做 PPT 就必须装** |
| `editable-research-ppt` | ~217 MB | 上游 MIT + 第三方声明 | MIT / Noto CJK (OFL) | `ppt-master` 不可用时的兜底 |

### 2.1 装 ppt-master-skill

```bash
# 1) 拿到上游仓库（以发行页给出的地址为准）
git clone --depth 1 <上游仓库地址> ~/.dsh/skills/ppt-master-skill

# 2) 确认 SKILL.md 在根目录
ls ~/.dsh/skills/ppt-master-skill/SKILL.md

# 3) 让流水线找得到它
export PAPER_SKILL_ROOT="$HOME/.dsh/skills;$HOME/.dsh/skills/paper-deck-pipeline/install/vendor"
```

Windows：

```powershell
$env:PAPER_SKILL_ROOT = "$HOME\.dsh\skills;$HOME\.dsh\skills\paper-deck-pipeline\install\vendor"
```

### 2.2 装 editable-research-ppt（可选兜底）

同上，clone 到 `~/.dsh/skills/editable-research-ppt`。
它体积大（含 Noto CJK 字体），只在 `ppt-master` 装不上时才需要。

### 2.3 验证

```bash
python install/check_deps.py
```

`ppt-master-skill` 那行应该从 `✘` 变成 `✔`（脚本会打印它实际找到的路径）。

---

## 3. `PAPER_SKILL_ROOT` 怎么解析

子 skill 的实际路径**不写死在任何脚本里**，统一按这个顺序找：

```text
环境变量 PAPER_SKILL_ROOT（; 或 : 分隔多个路径）
  → <paper-deck-pipeline>/install/vendor/
  → 宿主的 skills 目录
```

`install/check_deps.py` 会按这个顺序探测并**打印每个子 skill 的真实路径**——跑一次看打印结果，别猜。

---

## 4. 加载方式：读文件 + 跑脚本，**不是** `skill()` 调用

这一条踩过坑，必须照做。

`skill` 工具**只能加载本会话 available_skills 里列出的 skill**。
像 `ppt-master-skill`、`zotero-word-cite` 这类标了 `disable-model-invocation: true` 的入口，直接调用会失败：

```text
skill("ppt-master-skill")  →  Error: skill "ppt-master-skill" is not available for model invocation
```

所以正确姿势是**读它的 SKILL.md + 跑它的脚本**：

| 要用的子 skill | 读这个文件 | 跑这些脚本 |
|---|---|---|
| ppt-master | `$PAPER_SKILL_ROOT/ppt-master-skill/SKILL.md` → `workflows/routing.md` → `workflows/edit-native-pptx.md` | 同目录 `scripts/` |
| zotero-word-cite | `$PAPER_SKILL_ROOT/zotero-word-cite/SKILL.md` | `scripts/zcite_docx.py` |
| docx-style-retypeset | `$PAPER_SKILL_ROOT/docx-style-retypeset/SKILL.md` | `scripts/retypeset.py verify` |

**先 `ls` 确认路径存在再读**；路径随安装方式变化，别硬编码进脚本，用 `SKILL_DIR` 变量传。

`ppt-master` 的强制顺序：

```text
读 SKILL.md
  → python "${SKILL_DIR}/scripts/attribution_guard.py"   ← 非 0 立即停，不许绕过
  → routing.md
  → 选唯一一条路由
  → 只读该路由的文档
```

---

## 5. 明确不用的东西

| 东西 | 为什么不用 |
|---|---|
| `impeccable` | 前端 UI 设计，跟去 AI 味没关系 |
| `openfic-deslop` | 只适用小说 |
| `gpt-researcher`（gptr） | 其 MCP 已从作者环境移除，资产过期。网页检索走 `searchlight` |
| Better BibTeX | 本流水线用 Zotero 条目 8 位 key，不依赖 BBT citekey |

---

## 6. 想加自己的子 skill

1. 放在 `install/vendor/<你的名字>/`，含 `SKILL.md`（frontmatter 写 `name` / `description`）
2. 在 `install/install.py` 的 `install_vendor()` 里不用改——它会**自动扫 `vendor/` 下所有带 `SKILL.md` 的目录**
3. 在 `install/check_deps.py` 的子 skill 清单里加一行（名字、要干什么、必需与否）
4. 在主 `SKILL.md` §6 的表里加一行（何时调用、注意事项）
5. 在 `docs/SKILLS.md`（本文件）加一行
6. **必须自证许可证**：把你的 LICENSE 放进 `<你的名字>/`，并在 `THIRD_PARTY_NOTICES.md` 里登记

改完跑一遍：

```bash
python install/check_deps.py    # 确认新 skill 被认出来
```

---

## 7. 第三方组件与授权

内嵌的 8 个子 skill 分两类，授权不同，分发前必须区分：

- **本项目原创（Apache-2.0）**：`zotero-word-cite`、`docx-style-retypeset`、`chem-formula-format`、`mcp-call-recipes`，
  目录下 `LICENSE` 是本仓库许可副本。
- **改编自上游 MIT 项目**：`humanize-paper`、`clean-user-facing-text`、`remove-ai-marks`、`ref-downloader`，
  目录下保留**上游 MIT 原文**（`LICENSE`）与 `NOTICE.md`（来源与改动），**不受 Apache-2.0 覆盖**。

逐条来源、版权人与改动见根目录 `THIRD_PARTY_NOTICES.md` §3。

**特别注意 `zotero-word-cite` 内含的 `assets/citeproc_commonjs.js`**：
它是 citeproc-js，授权为 **CPAL-1.0 或 AGPL-3.0 双许可**（个人/研究场景选 CPAL，闭源商业分发需注意 AGPL 条款）。
分发前请自行确认你的使用方式是否满足这两个许可之一。

同样地，本包 `scripts/extract_pdf.py` / `scripts/render_pdf.py` 依赖 **PyMuPDF（AGPL-3.0）**，
闭源商业场景请换成非 AGPL 的 PDF 库（`pypdf` / `pdfplumber`）。
详见 [`DEPENDENCIES.md`](DEPENDENCIES.md)。
