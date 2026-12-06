# 把配置交给 AI（agent 一键配置）

现在配环境基本都是「让 agent 干」。这页给两样东西：

1. 一段**可以直接粘给 AI 的话**（§1）——它读完就知道顺序、约束和验收标准；
2. 一份**机器可验的契约**（§2–§5）——每步的命令、期望输出、失败怎么办。

人自己配也行，走 `docs/INSTALL.md`；两者不冲突。

---

## 1. 粘给 AI 的那段话

```text
任务：把 paper-deck-pipeline 配到本机可用（Windows，PowerShell 或 Git Bash）。

仓库：https://github.com/juemu536476849/paper-deck-pipeline

硬性要求：
1. 非交互：不要等我回答，能自动做的全做掉；必须我手动点的（登录、弹窗、装 WPS）一次性列出来。
2. 幂等：每步先查后装，重复跑不报错、不重复装。
3. 不伪造：任何「已装好」都必须有本轮真实命令输出支撑；装不上就写清哪项、为什么、哪段降级。
4. 顺序：
   a. 读 SKILL.md 的 §0 铁律 11 和 docs/INSTALL.md；
   b. python install/check_deps.py --json 看 missing；
   c. 按 missing 装 Python 依赖与 7 个必装 MCP（zotero、reference、academic、searchlight、
      playwright、cas-journal、markitdown-pdfimg；wps 不装），配置片段用 install/mcp.example.json；
   d. Zotero：客户端 + 本地 API(127.0.0.1:23119) + 3 个插件 + 中科院分区 CSL 样式；
   e. python install/install.py 装 skill 与内嵌子 skill；
   f. 重跑 check_deps --json 直到 mcp.ok=true 且 missing 为空；
   g. 每个 MCP 真实调用一次最小请求验证（见 §4），最后输出结果表。

禁止：改全局代理/环境变量；跳过验证直接宣布成功；把 MCP 配进浏览器。
```

---

## 2. 机器契约（agent 按这个判成败）

| 命令 | 期望 | 失败时 |
|---|---|---|
| `python -V` | ≥ 3.8 | 先装 Python，再继续 |
| `node -v` | ≥ 18 | `zcite_docx.py` 依赖它，装 Node LTS |
| `python install/check_deps.py --json` | `"mcp": {"ok": true, "missing": []}` | 按 `mcp.next` 处理 |
| `python install/install.py` | 退出码 0，末尾打印装到哪个 `skills` 目录 | 读报错，常见是路径权限/未装 Node |
| `curl -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?limit=1"` | 返回 JSON 数组 | Zotero 没开，或没开本地 API 端口 |

`check_deps.py --json` 的关键字段：

```json
{
  "missing": [],                     // 硬依赖缺失（Python/Node/Zotero/子 skill/字体）
  "mcp": {
    "need": ["zotero", "..."],       // 7 个必装
    "optional": ["wps"],             // 可选
    "found": 3,                      // 扫到的宿主配置文件数
    "missing": [],                   // 缺的 server
    "ok": true,                      // 全齐才是 true
    "next": []                       // 不齐时给下一步命令
  },
  "sections": [ {"name": "...", "rows": [...]} ]
}
```

退出码：`0` 硬依赖齐全；`1` 有缺失（JSON 照样输出，只是 `missing` 非空）。
人看的版本去掉 `--json`，`--quiet` 只报缺的。

---

## 3. 七个 MCP 的配置模板

`install/mcp.example.json` 是完整可抄的 `mcpServers` 段（7 个必装，`wps` 单独注释在文件里）。
把 `<MCP_HOME>` 换成你的安装根（默认 `~/.codex/mcp`），`<论文工作区>` 换成实际目录，然后：

- DeepSeek Harness：写进 `~/.dsh/mcp.json`（键名 `mcpServers`）
- Codex：写进 `~/.codex/config.toml` 的 `[mcp_servers.<name>]`
- Claude Code：写进 `~/.claude.json` 的 `mcpServers`
- 用 magpie 之类的聚合器：在它的库里登记，按 agents 下发（`check_deps.py` 认这种）

装法逐个在 `references/mcp-setup.md` §3；注册与最小调用在 §4。

---

## 4. 每个 MCP 的最小验证（装完必须真调一次）

| server | 最小请求 | 通过的样子 |
|---|---|---|
| zotero | `search`，`query="test"`, `limit=1` | 返回数组（空也算通） |
| reference | `search_papers`，`query="machine learning"` | 返回若干条题录 |
| academic | `search_papers`，`query="deep learning"`, `platform="IEEE"` | 返回若干条 |
| searchlight | `web_search`，`query="test"`, `backend="bing"` | 返回结果列表 |
| playwright | `browser_open` 打开 `https://example.com` | 拿到标题 |
| cas-journal | `search_journal`，`query="Nature"` | 返回分区/IF 字段 |
| markitdown-pdfimg | `convert_to_markdown`，`uri="file:<任一 PDF 绝对路径>"` | 返回 Markdown 文本 |

任一不过：记下来，按 `references/mcp-setup.md` §5 的格式写「哪个、为什么、哪段降级、下一步」。

---

## 5. 必须用户手动的事（agent 先收集，别硬试）

- Zotero 首次启动、登录、插件安装确认弹窗
- 需要代理才能访问的源（不要改全局代理，按用户既有方式）
- WPS 安装（`wps` MCP 可选，没有就用 LibreOffice）
- 管理员权限的安装（系统级 Python/Node）
- 中科院分区 CSL 样式若需从 Zotero 样式库下载，可能要在 Zotero 里点确认

agent 的做法：把这些**一次性列成清单**给用户，用户点完再继续，不要每一步都打断。

---

## 6. 验收

全部跑完后应满足：

```bash
python install/check_deps.py --json | python -c "import sys,json; d=json.load(sys.stdin); print(d['missing'], d['mcp']['ok'], d['mcp']['missing'])"
# 期望输出：[], True, []
```

再把 §4 七个最小请求各调一次，全通过才算配好。之后回到 `SKILL.md` §2，从第零步开始用。
