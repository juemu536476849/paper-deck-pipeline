# 从 0 开始安装（完整上手向导）

> 全程大约 40–60 分钟。八步走完，体检全绿就能开工。
> 只想照着做的话，**每一步做完就往下走**，不要跳。
>
> 这个 skill 的**主用途是写课程论文**：选题 → 找文献 → 精读 → 写作 → 去 AI 味 → 引注 → 排版 → 答辩 PPT。
> 下面这八步就是为这条链准备的；只想用文献检索或只想出 PPT，也可以只跑其中一段。

---

## 0. 你需要准备什么

| # | 东西 | 必需 | 装哪儿 | 备注 |
|---|---|---|---|---|
| 1 | 一个能跑 skill 的 agent 宿主 | ✅ | 本机 | 支持 `skill` 工具 + MCP + Python/Node 执行即可（DeepSeek Harness / Codex / Claude Code 等） |
| 2 | **Python ≥ 3.8** | ✅ | <https://www.python.org/downloads/> | 装时勾选 **Add python.exe to PATH** |
| 3 | **Node.js ≥ 18** | ✅ | <https://nodejs.org/> | `zcite_docx.py` 要跑 |
| 4 | **Zotero 7+** | ✅ | <https://www.zotero.org/download/> | 引注引擎，见 [`ZOTERO.md`](ZOTERO.md) |
| 5 | 4 个中文字体 | ✅ | 系统自带 | 宋体 SimSun、黑体 SimHei、Times New Roman、Times New Roman Bold |
| 6 | Microsoft Edge | 🟡 | 系统自带 | `ref-downloader` 下载文献时复用 Edge profile |
| 7 | LibreOffice | 🟡 | <https://www.libreoffice.org/> | 导 PDF 用；没有就退回 WPS COM / Chrome headless |
| 8 | 论文母版 `.docx` | 🟡 | 放工作区 | 没有就用随包占位母版，样式会差一截 |
| 9 | PPT 模板 `.pptx` | 🟡 | 放工作区 | **必须自己提供**，流水线不自带 |

字体检查（Windows）：

```powershell
Get-ChildItem "$env:WINDIR\Fonts" | Where-Object { $_.Name -match "simsun|simhei|times" } | Select-Object -ExpandProperty Name
```

macOS/Linux 用 `fc-list | grep -iE "simsun|simhei|times"`。缺 Times New Roman 的，Word 里一般自带，去 Office 安装目录找。

---

## 1. 第 1 步：装主 skill

```bash
git clone <本仓库地址>
cd paper-deck-pipeline
python paper-deck-pipeline/install/install.py
```

安装器干三件事：

1. 把 `paper-deck-pipeline/` 装进你的 skills 目录（自动探测顺序：`~/.dsh/skills` → `~/.codex/skills` → `~/.config/magpie/skills`）
2. 把随包的内嵌子 skill 装到同一目录（`zotero-word-cite` / `docx-style-retypeset` / `humanize-paper` / `clean-user-facing-text` / `mcp-call-recipes` / `chem-formula-format` / `ref-downloader` / `remove-ai-marks`）
3. 把引注样式 CSL 复制进 `<ZOTERO_DATADIR>/styles/`

常用参数：

```bash
python paper-deck-pipeline/install/install.py --skills-dir ~/.codex/skills   # 指定目标目录
python paper-deck-pipeline/install/install.py --dry-run                      # 只看会做什么，不写盘
python paper-deck-pipeline/install/install.py --csl-only                     # 只装引注样式
python paper-deck-pipeline/install/install.py --no-vendor                    # 只装主 skill
```

已存在的同名目录会先备份成 `.bak` 再替换，不会直接删你的东西。

装完**重启你的 agent 会话**，让它重新扫描 skills 目录。

---

## 2. 第 2 步：装 Python 依赖

```bash
pip install -r paper-deck-pipeline/install/requirements.txt
```

| 包 | 干什么 | 缺了会怎样 |
|---|---|---|
| `python-docx` | 生成 / 改写 Word | S5 全废 |
| `lxml` | Word 样式重排（`docx-style-retypeset`） | S5 样式核验跑不了 |
| `PyMuPDF` | 抽 PDF 全文、渲染 PDF 目检 | S2 抽全文、S6 目检全废 |
| `python-pptx` | 读 PPT 模板页数与比例 | S0 模板自检认不出 PPT |

---

## 3. 第 3 步：Zotero + 插件 + 引注样式

**完整步骤见 [`ZOTERO.md`](ZOTERO.md)**，包括：装 Zotero → 设数据目录 → 装 3 个必备插件 → 装引注样式 → 核验样式。

这里只列最短路径：

1. 装 Zotero 7+
2. 装 3 个必备插件：**Ethereal Style**、**Translate for Zotero**、**Zotero 插件市场**
3. 重启 Zotero → 编辑 → 首选项 → 引用 → 样式 → 选「GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）」
4. 设环境变量 `ZOTERO_DATADIR`

---

## 4. 第 4 步：配 MCP

**这一步脚本不会替你做。** `install.py` 只装 skill 和引注样式，**不下载、不注册任何 MCP 服务器**；
`check_deps.py` 只读配置做体检，也**不会替你写配置**。MCP 要你自己按下面的指南配一次。

**完整步骤见 [`MCP.md`](MCP.md)**。

最关键的一条：Zotero 的本地 API 端口是 `23119`，MCP 侧要指到它。装完 MCP 后确认 `zotero`、`reference`、`academic`、`searchlight`、`playwright` 五个都通。

> **想直接交给 AI 配：读 `docs/AGENT-SETUP.md`（§1 是一段可粘贴的 prompt，§2 是机器可验契约）。**
>
> **不想自己配也行**：skill 的铁律 11 规定，agent 读到 skill 就先体检这七个 MCP 在不在位（`wps` 除外），
> **缺的本轮当场装上**（配方在 `references/mcp-setup.md`，agent 照着走）。
> 手配是为了让第一次装可控；agent 自动补装是兜底，不是替代。

---

## 5. 第 5 步：装上游 PPT skill

S7 出 PPT 用的 `ppt-master-skill` 有 80 MB 出头，**没有内嵌在包里**（体积 + 独立授权）。
**完整步骤见 [`SKILLS.md`](SKILLS.md)`。**

一行版本：

```bash
git clone --depth 1 https://github.com/<上游仓库> ~/.dsh/skills/ppt-master-skill
```

---

## 6. 第 6 步：放母版和 PPT 模板

| 文件 | 放哪 | 怎么指定 |
|---|---|---|
| 论文母版 `.docx` | 工作区或课程根目录，命名 `模版*.docx` | 自动探测（优先工作区/课程根目录的 `模版*.docx`），也可用 `PAPER_TEMPLATE_DOCX` 指死 |
| PPT 模板 `.pptx` | 工作区 | `PAPER_PPT_TEMPLATE`，或让流水线在 S0 自检时认 |

```bash
export PAPER_TEMPLATE_DOCX="/path/to/模版.docx"
export PAPER_PPT_TEMPLATE="/path/to/模板.pptx"
```

> 随包的 `assets/模版_占位.docx` 只是**占位样例**：A4、宋体+Times New Roman、标准标题层级。
> 它能跑通全流程，但**不替代你的学校母版**——学校母版通常还有页眉页脚、页码域、特定的封面和表格格式。
> 换母版只需把 `.docx` 放好，重跑 S0 自检即可，**不要回写占位母版**。

---

## 7. 第 7 步：体检

```bash
python paper-deck-pipeline/install/check_deps.py
```

它会逐项打 ✔ / ✘ / !，并给出「下一步」提示：

```text
[运行时]      ✔ Python 3.12.6
[Python 依赖] ✔ python-docx / lxml / PyMuPDF / python-pptx
[Node 依赖]   ✔ Node.js v24.19.0（zcite_docx.py 需要）
[Zotero]      ✔ 本地 API 可达 / ✔ 数据目录 / ✔ styles 目录 / ✔ 已装 CSL
[子 skill]    ✔ zotero-word-cite …（逐个列路径）
[字体]        ✔ 宋体 / ✔ 黑体 / ✔ Times New Roman
[可选组件]    ! LibreOffice 没装 → 导出 PDF 改用 WPS COM / Chrome headless
[MCP]         ! 没找到配置文件 → 见 docs/MCP.md
```

**全绿再开工。** 缺 Zotero 插件就出不了引注域，缺子 skill 就出不了 PPT。

退出码：`0` = 必备项齐全；`1` = 有必备项缺失。

---

## 8. 第 8 步：试跑

在你的 agent 里说一句话触发：

```text
帮我写课程论文，主题是「XXX」
```

流水线会先问你三件事（**要哪几样交付物 / 论文多少字 / PPT 多少张**），答完才开始检索。
想先看看它长什么样，可以只让它做 S0：

```text
用 paper-deck-pipeline 帮我规划一篇关于「XXX」的课程论文，先给我大纲
```

---

## 9. 环境变量总表

写进你的 shell 配置（`~/.bashrc` / `~/.zshrc` / PowerShell `$PROFILE`）：

| 变量 | 必填 | 默认 | 含义 |
|---|---|---|---|
| `ZOTERO_DATADIR` | 🟡 | `~/Zotero` | Zotero 数据目录（含 `storage/`、`styles/`） |
| `PAPER_TEMPLATE_DOCX` | 🟡 | 自动探测 | 论文母版 `.docx` 绝对路径 |
| `PAPER_PPT_TEMPLATE` | 🟡 | 无 | PPT 模板 `.pptx` 绝对路径 |
| `PAPER_WORKSPACE` | 🟡 | 当前工作目录 | 项目工作区根 |
| `PAPER_SKILL_ROOT` | 🟡 | `<skill>/install/vendor` | 子 skill 搜索根，`;` 分隔多个路径 |
| `WATERMARKS_URL` | ⚪ | `http://127.0.0.1:8765` | 去 AI 痕服务地址；不可达时该步跳过并如实告知 |

Windows PowerShell 示例：

```powershell
$env:ZOTERO_DATADIR = "$env:USERPROFILE\Zotero"
$env:PAPER_TEMPLATE_DOCX = "<你的课程目录>\模版.docx"
[Environment]::SetEnvironmentVariable("ZOTERO_DATADIR", "$env:USERPROFILE\Zotero", "User")  # 永久
```

---

## 10. 常见故障

| 症状 | 原因 | 处理 |
|---|---|---|
| `ModuleNotFoundError: docx` | pip 没装 / 装到别的解释器 | `python -m pip install -r install/requirements.txt`（用 `python -m pip` 保证装到当前解释器） |
| `check_deps.py` 说找不到 Zotero API | Zotero 没开，或用了自定义数据目录但端口没起 | 启动 Zotero；自定义数据目录的启动参数 `-datadir "..."` 别漏 |
| 浏览器打开 23119 显示 `Request not allowed` | 正常，Zotero 故意挡浏览器 | 用 `curl` 检查 |
| `zcite_docx.py` 报 node 错 | Node 没装或不在 PATH | 装 Node 18+ |
| 引注域全是 `[@ABCD1234]` 没替换 | 脚本没跑到 / key 不匹配 | 核对 `paper-project.json` 里的 sources key 与 Zotero 条目 key |
| 参考文献表冒 DOI | 样式选错了 | 见 [`ZOTERO.md` §3.4](ZOTERO.md) 逐条核 |
| skill 列表里看不到 `paper-deck-pipeline` | 宿主没重扫 skills 目录 | 重启会话；确认装到了宿主真正读的那个目录 |
| 抽 PDF 全文失败 | 没装 PyMuPDF | `pip install PyMuPDF` |
| 渲染 PDF 目检失败 | 没装 LibreOffice | 装它，或改用 WPS COM / Chrome headless |
| 去 AI 痕那步跳过 | `WATERMARKS_URL` 服务没起 | 起服务，或接受跳过（流水线会如实告知，不本地兜底） |

---

## 11. 卸载

```bash
rm -rf ~/.dsh/skills/paper-deck-pipeline
rm -rf ~/.dsh/skills/{zotero-word-cite,docx-style-retypeset,humanize-paper,clean-user-facing-text,mcp-call-recipes,chem-formula-format,ref-downloader,remove-ai-marks}
rm -f "$ZOTERO_DATADIR/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl"
```

备份目录 `*.bak` 会被安装器保留，需要的话自己删。

---

## 12. 下一步

| 想做的事 | 看哪 |
|---|---|
| 把 Zotero 彻底配好（插件、样式） | [`ZOTERO.md`](ZOTERO.md) |
| 配 8 个 MCP | [`MCP.md`](MCP.md) |
| 装上游 PPT skill / 理解子 skill 分工 | [`SKILLS.md`](SKILLS.md) |
| 理解 S0–S7 各阶段在干什么 | [`ARCHITECTURE.md`](ARCHITECTURE.md) |
| 查某个依赖是谁、什么许可证 | [`DEPENDENCIES.md`](DEPENDENCIES.md) |
| 二次开发 / 拆模块 | [`ARCHITECTURE.md` §5](ARCHITECTURE.md) |
