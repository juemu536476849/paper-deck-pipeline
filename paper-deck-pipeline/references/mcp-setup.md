# MCP 七件套（wps 可选）：体检与补装（agent 照着做）

> 这页是**操作手册**，不是给人读的说明书。铁律 11 要求：读到 `paper-deck-pipeline` 就必须先查这 7 个 MCP 在不在位（`wps` 可选），
> 缺的**本轮当场装上**，装完才往下走。照着 §1→§4 走一遍就行。

---

## 1. 七个必须是哪七个（`wps` 可选）

| server | 用在哪 | 上游 | 入口（本机实测可用） |
|---|---|---|---|
| `zotero` | S1 导文献 / S2 建分类取 key / S5 引注 | PyPI `pyzotero`（**不是** `mcp-zotero`，见 §3.1） | `pyzotero-mcp --enable-writes --enable-deletes` |
| `reference` | S1 多库学术检索（Europe PMC / Crossref / OpenAlex…） | [`ReferenceMCP`](https://github.com/eduardofarina/ReferenceMCP) | `python server.py` |
| `academic` | S1–S2 全文抓取（arXiv / ACM / IEEE / CNKI / 万方） | [`academic-mcp`](https://github.com/heisenbear-rebirth/academic-mcp) | `python server.py` |
| `searchlight` | S1–S2 免费网页搜索 + 正文抽取 | PyPI `searchlight-mcp`（[`smart-web-search`](https://github.com/McKenzieIT/smart-web-search)） | `python -m searchlight` |
| `playwright` | S1–S2 真浏览器：巡站、验证码页、下 PDF | `@playwright/mcp`（Microsoft 官方） | `npx -y @playwright/mcp@latest` |
| `cas-journal` | S1 分区 / JCR 影响因子 / CCF | [`cas-journal-mcp`](https://github.com/Cuberskyleaf/cas-journal-mcp) | `python server.py`（见 §3.6） |
| `markitdown-pdfimg` | S2/S8 PDF → Markdown、抽图 | PyPI `markitdown-mcp`（+ pdfimg 补丁） | `python -m markitdown_mcp`（见 §3.7） |

只有 `wps`（S6 的 WPS 操作，可用 LibreOffice 顶）是**可选**：缺了不算没配好。
其余 7 个全都要，缺哪个补哪个。

**装不上任何一个**：如实报告「哪个没装上、为什么、哪一段因此降级」，并把受影响阶段标成降级执行。
**严禁假装装好了**——那是铁律 9 禁止的「编造」。

---

## 2. 怎么查（从便宜到权威）

### 2.1 看自己的工具清单（最准、零成本，先做这步）

宿主已注册的 MCP，会以 `<server>__<tool>` 的形式出现在你的工具列表里。七个前缀：

```
zotero__   reference__   academic__   searchlight__   playwright__   cas-journal__   markitdown-pdfimg__
```

- 七个前缀都在 → 已注册，直接跳 §4 验证（`wps__` 有没有都不影响）。
- 缺哪个 → 记下来，走 §3 装那个。
- 一个前缀都没有 → 宿主根本没加载 MCP 配置，走 §3 装完还要 §4 注册。

### 2.2 看宿主配置（确认「写了但没生效」）

存在哪个算哪个，**全扫一遍**（不要只看第一个）：

| 宿主 | 路径 | 结构 |
|---|---|---|
| DeepSeek Harness | `~/.dsh/mcp.json` | `{"mcpServers": {...}}` |
| Codex | `~/.codex/config.toml` | `[mcp_servers.<name>]` |
| Claude Code | `~/.claude.json` | `{"mcpServers": {...}}` |
| MCP 库托管（magpie 等） | `~/.config/magpie/library.json`、`~/.config/magpie/mcp-hub-servers.json` | 每条 `name` / `transport` / `command` / `args` / `env` |

### 2.3 看安装实体（确认「装没装」）

默认安装根 `~/.codex/mcp/`（可用环境变量 `MCP_HOME` 覆盖）：

```
zotero-mcp-venv/      # pyzotero-mcp
reference-mcp/        # .venv + server.py
academic-mcp/         # .venv + server.py
searchlight-venv/     # python -m searchlight
cas-journal-mcp/      # .venv + server.py
markitdown-venv/      # -m markitdown_mcp
```

`playwright` 不落盘（走 npx 缓存），查 `npx -y @playwright/mcp@latest` 能否拉起来即可。

---

## 3. 怎么装（逐个）

**统一原则**
1. **每个 server 一个独立 venv**，不要装进系统 python——依赖会串（本机 `mcp` 2.x 与旧版 FastMCP 就串过）。
2. **Windows 的 `command` 必须绝对路径**，相对路径很多宿主解析不到。
3. 三个 python server 一律带 `PYTHONIOENCODING=utf-8` + `PYTHONUTF8=1`，否则中文输出乱码。
4. 装在 `MCP_HOME` 下（默认 `~/.codex/mcp`），别散在各处。
5. 下载慢可以在**单条命令**上加临时代理（如 `pip install --proxy socks5h://127.0.0.1:<你的代理端口>`），
   **不要改全局环境变量或系统代理设置**。

### 3.1 `zotero` —— 有坑，看清楚再装

> ⚠️ **实测坑（2026-12-02）**：PyPI 的 `mcp-zotero` 0.3.0 在 mcp 2.x 下**启动即崩**：
> ```
> ModuleNotFoundError: No module named 'mcp.server.fastmcp'.
> This is mcp 2.x, where FastMCP was renamed to MCPServer ...
> ```
> **装 `pyzotero`（1.15.x 实测可用），不要装 `mcp-zotero`。**

```bash
python -m venv "$MCP_HOME/zotero-mcp-venv"
"$MCP_HOME/zotero-mcp-venv/Scripts/pip.exe" install pyzotero
```

- 入口：`$MCP_HOME/zotero-mcp-venv/Scripts/pyzotero-mcp.exe`
- 参数：**`--enable-writes` 必须开**（S1 导文献要写库）；`--enable-deletes` 可选（清理误导入用）。
- 前置：Zotero 客户端已启动，本地 API 可达（**不要用浏览器访问 23119**）：
  ```bash
  curl -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?limit=1"
  ```
- 库 ID / 私有 key：`Zotero → 编辑 → 首选项 → 高级 → 密钥`，配进 MCP 的 `env`。

### 3.2 `reference`

```bash
git clone https://github.com/eduardofarina/ReferenceMCP "$MCP_HOME/reference-mcp"
cd "$MCP_HOME/reference-mcp" && python -m venv .venv
.venv/Scripts/pip.exe install -e .
```

### 3.3 `academic`

```bash
git clone https://github.com/heisenbear-rebirth/academic-mcp "$MCP_HOME/academic-mcp"
cd "$MCP_HOME/academic-mcp" && python -m venv .venv
.venv/Scripts/pip.exe install -r requirements.txt
```

### 3.4 `searchlight`

```bash
python -m venv "$MCP_HOME/searchlight-venv"
"$MCP_HOME/searchlight-venv/Scripts/pip.exe" install searchlight-mcp
```

需要 **Python ≥ 3.10**。入口是模块：`python -m searchlight`。

### 3.5 `playwright`

不装包，`npx -y @playwright/mcp@latest` 会自动拉。**但浏览器要装好**：

```bash
npx playwright install chromium
```

### 3.6 `cas-journal`

```bash
git clone https://github.com/Cuberskyleaf/cas-journal-mcp "$MCP_HOME/cas-journal-mcp"
cd "$MCP_HOME/cas-journal-mcp" && python -m venv .venv
.venv/Scripts/pip.exe install -r requirements.txt
```

入口是 `server.py`（不是 `-m`）：`command` 指 venv 的 `python.exe`、`args` 指 `server.py`。加 `FASTMCP_QUIET=1` 压日志。

### 3.7 `markitdown-pdfimg`

```bash
python -m venv "$MCP_HOME/markitdown-venv"
"$MCP_HOME/markitdown-venv/Scripts/pip.exe" install markitdown-mcp
```

入口 `-m markitdown_mcp`。标准包只有 `convert_to_markdown`；`extract_pdf_images` 要 pdfimg 补丁包，
拿到目录后 `pip install -e <pdfimg目录>/src` 覆盖同名模块。`PDF_IMG_ALLOWED_DIR` 指向论文工作区，限制写图范围。

---

## 4. 注册 + 验证（装完必须做，否则宿主根本不知道有它）

### 4.1 注册片段（Windows，路径按实际替换成绝对路径）

```json
{
  "mcpServers": {
    "zotero": {
      "command": "<MCP_HOME>/zotero-mcp-venv/Scripts/pyzotero-mcp.exe",
      "args": ["--enable-writes", "--enable-deletes"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "reference": {
      "command": "<MCP_HOME>/reference-mcp/.venv/Scripts/python.exe",
      "args": ["<MCP_HOME>/reference-mcp/server.py"]
    },
    "academic": {
      "command": "<MCP_HOME>/academic-mcp/.venv/Scripts/python.exe",
      "args": ["<MCP_HOME>/academic-mcp/server.py"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "searchlight": {
      "command": "<MCP_HOME>/searchlight-venv/Scripts/python.exe",
      "args": ["-m", "searchlight"],
      "env": { "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1" }
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    }
  }
}
```

Codex 写 `~/.codex/config.toml`：

```toml
[mcp_servers.zotero]
command = "<绝对路径>/pyzotero-mcp.exe"
args = ["--enable-writes", "--enable-deletes"]
```

**改宿主配置前先备份**（`<原文件>.bak`），改完**回读校验**（JSON 用 `json.load`、TOML 用 `tomllib` 解析一遍，确认没写坏）。

### 4.2 验证（每个 server 至少调一次最小请求）

| server | 最小验证调用 |
|---|---|
| `zotero` | 查一条条目 / 列分类（确认 23119 通、key 生效） |
| `reference` | 一次极窄检索（如按 DOI 查一篇） |
| `academic` | 读一篇已知 DOI 的元数据 |
| `searchlight` | 一次单词搜索 |
| `playwright` | 打开一个 about:blank 页面取快照 |

- **写操作要确认**：zotero 的写/删是真写库，第一次先跑只读工具。
- **超时**：冷启动的大服务（academic、playwright）第一次调用慢是正常的；**别连发**，慢就缩查询范围再试一次。
- **报错先查 schema**：参数必须嵌在 `arguments` 里，平铺参数会被静默丢弃（详见 `docs/MCP.md` §4）。

### 4.3 注册完还不生效

多数宿主需要**重启 / 重新加载 MCP 列表**才认新配置。重启后回到 §2.1 再看工具列表有没有前缀；
还是没有，就把「已装好但宿主未加载」如实报告给用户，别自己反复重装。

---

## 5. 装不上时的降级说明（照这个格式说，别含糊）

```
MCP 七件套体检结果（wps 可选，未列入）：
  zotero             ✅ 已就位
  reference          ✅ 已就位
  academic           ❌ 没装上 —— 原因：<网络超时 / 无写权限 / 宿主不支持 stdio>
  searchlight        ✅ 已就位
  playwright         ✅ 已就位
  cas-journal        ✅ 已就位
  markitdown-pdfimg  ✅ 已就位
影响：S2 全文抓取改用 reference + playwright 兜底，CNKI/万方命中会变少；
      Zotero 写入与引注（zotero）不受影响。
下一步：<用户可做的具体动作，如「代理可用时重试」/「手动装 X 后重开宿主」>
```

**七个里缺任意一个就要写这段**（`wps` 除外），哪怕最终带着降级开工。
