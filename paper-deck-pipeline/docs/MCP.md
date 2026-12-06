# MCP 配置（8 个服务器，除 wps 外 7 个必装）

本流水线的"手"是 MCP：检索、下载、读 PDF、写 Zotero、导 PDF 都靠它。
`scripts/` 里的 Python 只做**结构化加工**（建页、套样式、算质检）。

> **运行时会自动补装。** 本 skill 的铁律 11 要求：agent 读到 skill 就先体检这 7 个 MCP 在不在位（`wps` 除外），
> **缺的本轮就装上**（装一个、注册一个、验一个），装不上的如实报告并标降级。
> agent 照着做的手册是 [`references/mcp-setup.md`](../references/mcp-setup.md)；
> 本页是给**人**看的配置说明（手工配置、原理、故障速查）。

---

## 1. 必需与可选一览

| 服务器 | 阶段 | 干什么 | 必需 | 上游 |
|---|---|---|---|---|
| `zotero` | S1–S2, S5 | 读写 Zotero 库：导入条目、建分类、查 key、取 CSL-JSON | ✅ | [`pyzotero`](https://pypi.org/project/pyzotero/)（PyPI `pyzotero`，入口 `pyzotero-mcp`；**不要用 `mcp-zotero`**，见 §3.1） |
| `reference` | S1 | 多库学术检索（Europe PMC、Crossref、OpenAlex…） | ✅ | [`ReferenceMCP`](https://github.com/eduardofarina/ReferenceMCP) |
| `academic` | S1–S2 | 全文抓取：arXiv / ACM / IEEE / CNKI / 万方 等 | ✅ | [`academic-mcp`](https://github.com/heisenbear-rebirth/academic-mcp) |
| `searchlight` | S1, S2 | 免费网页搜索 + 正文抽取（多后端） | ✅ | [`smart-web-search`](https://github.com/McKenzieIT/smart-web-search)（PyPI `searchlight-mcp`） |
| `playwright` | S1–S2 | 真浏览器：巡站、验证码页、下载 PDF | ✅ | `@playwright/mcp`（Microsoft 官方，`npx` 即可） |
| `cas-journal` | S1 | 中科院分区、JCR 影响因子、CCF 分区 | ✅ | [`cas-journal-mcp`](https://github.com/Cuberskyleaf/cas-journal-mcp) |
| `markitdown-pdfimg` | S2, S8 | PDF → Markdown、抽图 | ✅ | `markitdown-mcp` |
| `wps` | S6 | WPS 文档操作（导 PDF 等） | ⚪ | `wps-mcp` |

> 除 `wps`（S6 的 WPS 操作，有 LibreOffice 顶）外，其余 7 个都是**硬依赖**：
> `zotero` / `reference` / `academic` / `searchlight` / `playwright` / `cas-journal` / `markitdown-pdfimg`。
> 缺 `cas-journal` 只影响"分区/影响因子"筛选、缺 `markitdown-pdfimg` 可以用 `scripts/extract_pdf.py` 顶一阵，
> 但**配置阶段必须装齐**：没装齐 agent 读到 skill 会当场补装（铁律 11），别等到写正文才发现。

---

## 2. 三种配置方式

### 方式 A：宿主自带的标准 MCP 配置（通用，推荐）

**想直接抄：`install/mcp.example.json` 是 7 个必装 server 的完整 `mcpServers` 段**（占位符 `<MCP_HOME>`、`<论文工作区>` 自己替换）。

在宿主里加一个 `mcp_servers` 段。JSON 形态（多数宿主通用）：

```json
{
  "mcpServers": {
    "zotero": {
      "command": "/绝对路径/mcp/zotero-mcp-venv/Scripts/pyzotero-mcp.exe",
      "args": ["--enable-writes", "--enable-deletes"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "reference": {
      "command": "/绝对路径/mcp/reference-mcp/.venv/Scripts/python.exe",
      "args": ["/绝对路径/mcp/reference-mcp/server.py"]
    },
    "academic": {
      "command": "/绝对路径/mcp/academic-mcp/.venv/Scripts/python.exe",
      "args": ["/绝对路径/mcp/academic-mcp/server.py"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "cas-journal": {
      "command": "/绝对路径/mcp/cas-journal-mcp/.venv/Scripts/python.exe",
      "args": ["/绝对路径/mcp/cas-journal-mcp/server.py"],
      "env": { "FASTMCP_QUIET": "1", "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "searchlight": {
      "command": "/绝对路径/mcp/searchlight-venv/Scripts/python.exe",
      "args": ["-m", "searchlight"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    },
    "markitdown-pdfimg": {
      "command": "/绝对路径/mcp/markitdown-mcp-pdfimg/.venv/Scripts/python.exe",
      "args": ["-m", "markitdown_mcp"],
      "env": { "PDF_IMG_ALLOWED_DIR": "/你的/论文工作区" }
    }
  }
}
```

**Windows 注意**：`command` 必须是**绝对路径**，相对路径在很多宿主里解析不到。
Python 服务器建议用各自 venv 里的解释器，别用系统 python（依赖版本会串）。
`PYTHONIOENCODING=utf-8` / `PYTHONUTF8=1` 必加，否则 Windows 上中文工具名/输出会乱码。

**macOS/Linux**：把 `Scripts/python.exe` 换成 `bin/python`，`pyzotero-mcp.exe` 换成 `bin/pyzotero-mcp`。

**Codex 用户**：写 `~/.codex/config.toml`：

```toml
[mcp_servers.zotero]
command = "/绝对路径/mcp/zotero-mcp-venv/Scripts/pyzotero-mcp.exe"
args = ["--enable-writes", "--enable-deletes"]
```

**DeepSeek Harness 用户**：写 `~/.dsh/mcp.json`（结构同上，键名 `mcpServers`）。

### 方式 B：用 MCP 库管理（作者本机用的方式）

本机的 16 个 MCP 服务器是由一个 MCP 库统一托管的：配置落在
`~/.config/magpie/library.json`（每个服务器一条 `name` / `transport` / `command` / `args` / `env`），
库目录 `~/.config/magpie/library/`。
宿主侧只注册一个聚合入口（Codex 侧是 `http://127.0.0.1:<port>/mcp/magpie/hub/codex`），
子服务器在库界面里按会话开关。
**好处**：换宿主不用重配；**代价**：多了一层依赖。

### 方式 C：只装最小集先跑起来（**降级方案，不是推荐做法**）

```text
zotero + reference + academic + searchlight + playwright
```

这五个是本 skill 的**硬依赖**（铁律 11），agent 运行时缺哪个会当场补装。
真装不上时（例如 `academic` 的仓库拉不下来），可以先跑 `zotero + searchlight + playwright + reference`，
但**必须如实告诉用户**：全文抓取能力会变弱（CNKI / 万方命中减少），S2 改用 reference + playwright 兜底。

---

## 3. 逐个装

### 3.1 zotero（MCP 版）

```bash
python -m venv ~/.codex/mcp/zotero-mcp-venv
# Windows: ~/.codex/mcp/zotero-mcp-venv/Scripts/pip install pyzotero
# macOS/Linux: ~/.codex/mcp/zotero-mcp-venv/bin/pip install pyzotero
```

> ⚠️ **装 `pyzotero`，不要装 `mcp-zotero`**（2026-12-02 实测）。
> PyPI 的 `mcp-zotero` 0.3.0 在 mcp 2.x 下启动即崩：
> `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`
> （mcp 2.x 把 FastMCP 改名成 MCPServer 了）。`pyzotero` 1.15.x + `pyzotero-mcp` 入口实测可用。

装出来的可执行文件叫 `pyzotero-mcp`。
**必须带 `--enable-writes`**（S1 导文献要写库）；`--enable-deletes` 给清理误导入用，不开也能跑。

前置：Zotero 已启动且本地 API 可达（见 [`ZOTERO.md` §4](ZOTERO.md)）。
Zotero API 的库 ID / 私有 key 从 `Zotero → 编辑 → 首选项 → 高级 → 密钥` 取，配进环境变量或 MCP 的 `env`。

### 3.2 reference

```bash
git clone https://github.com/eduardofarina/ReferenceMCP ~/.codex/mcp/reference-mcp
cd ~/.codex/mcp/reference-mcp && python -m venv .venv
.venv/Scripts/pip install -e .
```

### 3.3 academic

```bash
git clone https://github.com/heisenbear-rebirth/academic-mcp ~/.codex/mcp/academic-mcp
cd ~/.codex/mcp/academic-mcp && python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
```

### 3.4 searchlight

```bash
python -m venv ~/.codex/mcp/searchlight-venv
~/.codex/mcp/searchlight-venv/Scripts/pip install searchlight-mcp
```

要求 Python ≥ 3.10。

### 3.5 playwright

不用装包，`npx -y @playwright/mcp@latest` 会自动拉。
但**浏览器要装好**：

```bash
npx playwright install chromium
```

### 3.6 cas-journal（必装）

```bash
git clone https://github.com/Cuberskyleaf/cas-journal-mcp ~/.codex/mcp/cas-journal-mcp
python -m venv ~/.codex/mcp/cas-journal-mcp/.venv
~/.codex/mcp/cas-journal-mcp/.venv/Scripts/pip install -r ~/.codex/mcp/cas-journal-mcp/requirements.txt
```

入口是仓库里的 `server.py`（不是 `-m`），注册时 `command` 指向 venv 的 `python.exe`、`args` 指向 `server.py`；
建议加环境变量 `FASTMCP_QUIET=1`（否则 stderr 会刷屏）。

### 3.7 markitdown-pdfimg（必装）

```bash
python -m venv ~/.codex/mcp/markitdown-venv
~/.codex/mcp/markitdown-venv/Scripts/pip install markitdown-mcp
```

`-m markitdown_mcp` 起服务。标准版只有 `convert_to_markdown`；**抽图**（`extract_pdf_images`）来自带 pdfimg 补丁的包——
拿到该目录后 `pip install -e <pdfimg目录>/src` 覆盖同名模块即可。环境变量 `PDF_IMG_ALLOWED_DIR` 限定它能往哪写图，
**指向你的论文工作区**，别指到整个盘。

### 3.8 wps（可选）

`wps-mcp` 需要本机装了 WPS；`S6` 导 PDF 用它更省事，没有就用 LibreOffice/Word。缺了不阻塞。

---

## 4. MCP 调用铁律（踩过坑的）

| 规则 | 说明 |
|---|---|
| **参数必须嵌在 `arguments` 里** | 写成平铺会被上游静默丢弃，下游收到 `{}` 然后报 `Missing required argument`。这是 MCP 报错的头号根因 |
| **不确定参数先查 schema，别试错** | 先 `list` / `schema` 看必填项，再发。同一条错参连发会触发 tool loop 告警 |
| **单次调用有超时上限** | 冷启动的大服务（academic 首次、playwright 点击、cas-journal 单查）会贴着上限。**拆小**：先列表再逐条取，缩小查询范围，失败可重试一次 |
| **403 / 反爬域名别硬啃** | `pubmed.ncbi.nlm.nih.gov`、`europepmc.org`、`pubs.acs.org`、`doi.org`、`sciencedirect.com` 用 `academic__read_paper_content` / `reference__search_by_doi` / playwright，别用网页抓取硬怼 |
| **不要用浏览器访问 `127.0.0.1:23119`** | Zotero 本地 API 会拒绝浏览器请求（`Request not allowed`）。用 `curl` 或 MCP 客户端 |
| **MCP 只做"触达"** | 别指望 MCP 一步出成品。建页、套样式、算质检是 `scripts/` 的活 |

---

## 5. 自检

```bash
python install/check_deps.py
```

会去找宿主 MCP 配置文件（`~/.dsh/mcp.json`、`~/.codex/config.toml`、`~/.codex/mcp/mcp.json`、
`~/.claude.json` 等），检测是**结构化解析**，不在配置文本里做子串匹配。

七个必装（`wps` 可选）逐项判定：`python install/check_deps.py --json` 里的 `mcp` 段给出 `need` / `missing` / `next`，
适合 agent 直接读；人看的话跑不带参数的那条。

主路径是直连——绝大多数人把 server 一个个写进自己的配置里，逐个精确比对 server 名，**找到就算过**。
找不到再看聚合器目录（magpie 等）：聚合时配置里只有一个 hub，真正的 server 存在库里、
按 `agents` 下发给各宿主，这里读得到也算过。**聚合器不是必需的**，装了能认、没装照常跑。
同样的规则也用在子 skill 上：盘上找得到 `SKILL.md` 就算过，找不到再看聚合目录有没有登记。

`zotero` / `reference` / `academic` / `searchlight` / `playwright` **五个**缺哪个会指名道姓报出来，
agent 照 `references/mcp-setup.md` 现装就行。注意**配置齐 ≠ 运行时可用**：最终以 agent 工具列表里的
`<server>__<tool>` 前缀为准（SKILL.md 铁律 11）。

手工逐个 ping（以 zotero 为例）：

```bash
curl -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?limit=1"
```

**全部不通时先查**：宿主重启过没有？MCP 配置路径写对没有？Python 解释器路径是不是绝对路径？`env` 里的 UTF-8 变量加了吗？

---

## 6. 故障速查

| 症状 | 原因 | 处理 |
|---|---|---|
| `Missing required argument … input_value={}` | 参数没嵌进 `arguments` | 改写法，先查 schema |
| `No tool is called X` | 工具名拼错 / 该 server 没开 | 用 `list` 确认真实工具名 |
| 调一次要 40 秒还超时 | 服务冷启动或查询太宽 | 拆小：先列表再逐条；缩小时间窗 |
| 中文乱码 | Windows 未设 UTF-8 | `env` 加 `PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1` |
| zotero MCP 连不上 | Zotero 没启动 / 库 key 没配 | 起 Zotero；`curl` 测 23119；配 key |
| playwright 找不到浏览器 | 没 `npx playwright install` | 装 chromium |
| `PDF_IMG_ALLOWED_DIR` 未设 | markitdown 拒绝抽图 | 设成你的工作区绝对路径 |
