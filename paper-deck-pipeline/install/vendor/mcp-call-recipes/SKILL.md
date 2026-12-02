---
name: mcp-call-recipes
description: 通过 magpie hub 调 MCP 工具时的参数速查与排错手册。含 12 个下游服务器（academic/cas-journal/zotero/reference/playwright/minimax/searchlight/markitdown-pdfimg/ssh/github/wps）常用工具的必填参数、可直接复制的调用样例、50 秒超时与 403 反爬的绕行方案。Use when calling mcp__magpie__call_tool, when a tool returns "Missing required argument"/"Field required"/input_value={}, when an MCP call times out, or when web_read/searchlight returns 403.
---

# MCP 调用速查（magpie hub）

## 0. 三条硬规则

1. **参数必须嵌在 `arguments` 里**，工具名只出现在 `name`：
   `{"name":"cas-journal__search_journal","arguments":{"name":"Nature"}}`
   平铺写法 `{"name":"…","query":"Nature"}` 会被上游静默丢掉，下游只收到 `{}`。
2. **不确定参数就先离线查**，别拿会话上下文试错：
   `python ~/.dsh/tools/mcp_guard/mcp_guard.py sig <server__tool>`（必填/可选/示例）
   `… list <server>`（该服务器有哪些工具）　`… schema <server__tool>`（完整 inputSchema）
3. **批量/长串调用走命令行**，发送前校验、不占会话上下文：
   `python ~/.dsh/tools/mcp_guard/mcp_guard.py call <server__tool> '{"k":"v"}'`
   校验失败退出码 2 并直接打印可用参数，工具报错退出码 1。

## 1. 各服务器速查

### academic（平台检索/下载；`platform` 默认 CNKI）
| 工具 | 必填 | 备注 |
|---|---|---|
| search_papers | query | platform ∈ CNKI/IEEE/ARXIV/AIAA/MDPI/PATYEE/DAWEI；慢，20–50s |
| get_paper_details | url | 拿摘要/关键词/DOI |
| read_paper_content | url, output_dir | 下载 PDF 并转 Markdown，慢 |
| download_paper | url, output_dir | 只下载 |
| convert_local_pdf | pdf_path, output_dir | 本地 PDF → Markdown |
| warmup_platform_auth | — | 会弹可见浏览器，先问用户 |

### cas-journal（分区/影响因子，全部必填简单）
`search_journal{name}`、`search_by_issn{issn}`、`search_cn_journal{name}`、`search_cn_by_issn{issn}`、
`compare_journals{names:[...]}`、`check_warning{name}`、`get_ccf_rank{venue}`；
`get_top_journals{field?,top_n?}`、`get_cn_core_journals{field?,system?,top_n?}`、`list_ccf_journals{rank?,top_n?}` 无需必填。
单次约 20s，一次只查一个刊。

### zotero（本地库）
`search{query?}`（可空=浏览）、`get_item{key}`、`get_fulltext{key}`、`get_children{key}`、
`list_collections{}`、`list_tags{}`、`create_item{item_type}`（其余 fields/creators/tags/collections 选填）、
`update_item{key,fields}`、`add_tags{key,tags}`、`add_attachment{item_key,file_path}`。
注意：参数名是 `key`，不是 `item_key`（除 add_to_collection/move_to_collection 这类）。

### reference（CSL 文献管理）
`search_papers{query}`、`search_by_doi{doi}`、`save_reference{doi}`、`get_paper_details{reference_id}`、
`format_citation{reference_id}`、`format_bibliography{reference_ids}`、`export_bibtex{}`、
`list_collections{}`、`list_references{collection?,tag?,limit?}`。
先 `list_styles{}` 再 `set_default_style{style}`。

### searchlight（免 key 搜索，403 高发）
`web_search{query}`、`web_read{url}`、`web_search_and_read{query}`、`search_config{action}`。
`web_read` 在 403 域名上必失败（见 §3），别重试。

### gptr（已移除，2026-11-17）
**整个服务器已从 magpie 删掉，不要再调用任何 `gptr__*` 工具**（`find_tools` 返回 `No tool matches "gptr"`）。
原因：`deep_research` 一轮 33–44s 贴 50s 硬上限（历史 45 次里 19 次超时、12 次空参数）；剩下的 `quick_search` 只有 DuckDuckGo 一条腿、5 条结果、`body` 固定截断 100 字符，6–13s，被 searchlight 全面覆盖；给它配的 `summarize`（group/small）单次 23s + 约 5000 prompt tokens，比调用方自己总结更慢更贵。
替代：`searchlight__web_search{query, backend:"bing"}` → `searchlight__web_read{url}`；学术用 `academic__search_papers` / `academic__read_paper_content`；成文自己写。
归档（源码/配置/恢复步骤）在本机 MCP 库的 `_removed/` 目录里，路径因机器而异，可自行查找 `gptr-mcp` 相关目录。

### playwright（真实浏览器）
`browser_navigate{url}` → `browser_snapshot{}`（拿真实 target）→ `browser_click{target}` /
`browser_type{target,text}`；`browser_evaluate{function}` 传函数字符串；
`browser_take_screenshot{scale}`（scale 必填，通常 1）；`browser_tabs{action}`；`browser_close{}`。
`browser_run_code_unsafe{code}` 只接受页面内 JS 表达式/async IIFE，**没有 require/process/import，也不是 Node 环境**。

### minimax（多媒体）
`generate_image{requests}`、`synthesize_speech{text}`、`submit_video_generation{prompt,model}`、
`query_video_generation{task_id,model}`、`get_voice_list{}`、`describe_images{image_info}`、`web_search{query}`、
`list_tools{}`、`tool_schema{tool_name}`、`call_tool{tool_name,arguments}`（这层嵌套是 minimax 自己的，不要和 hub 的 arguments 混）。

### markitdown-pdfimg
`convert_to_markdown{uri}`（本地绝对路径或 URL）、`extract_pdf_images{pdf_path,out_dir?,min_size?}`。

### ssh（远程主机）
`list-servers{}` → `execute-command{cmdString,connectionName?,directory?,timeout?}`、
`job-start{cmdString}` / `job-status{jobId}` / `job-kill{jobId}`、`upload{localPath,remotePath}`、
`download{remotePath,localPath}`、`read-file{remotePath}`、`write-file{remotePath,content}`。

### github（现成 token）
读：`get_me{}`、`search_repositories{query}`、`get_file_contents{owner,repo,path?}`、`list_issues{owner,repo}`、
`pull_request_read{method,owner,repo,pullNumber}`；
写：`create_issue`/`create_pull_request{owner,repo,title,head,base}` —— 写操作前先向用户确认。

### wps（WPS 组件，参数都包一层 params）
所有工具形如 `wps__wps_ppt_slides{"params":{"action":"…", …}}`，`params` 必填。
不确定内部字段时先看 `wps__wps_components{"params":{}}` 的能力清单。

### xiaohongshu
当前未注册任何工具，`find_tools` 查不到属正常。

## 2. 报错 → 处置

| 报错文本 | 原因 | 处置 |
|---|---|---|
| `Missing required argument … input_value={}` / `Field required` | 参数没进 `arguments`（平铺被丢） | 用 `guard.py sig` 查参数名后重发；**不要原样重试** |
| `No tool is called X` / `没有这个 MCP 工具` | 把 grep/read/save_token_expand 等非 MCP 工具塞进来了 | 改用原生工具，别走 call_tool |
| `didn't answer in 50s` | magpie 主程序写死的单次调用上限 | 拆小：缩小查询范围/分页/先列表再逐条取 |
| `403` / `Request not allowed` | 站点反爬 | 换 academic__read_paper_content / playwright 打开 |
| `locator … timeout` / `Execution context was destroyed` | 选择器猜错 / 页面跳转中操作 | 先 `browser_snapshot`，跳转后重新定位 |
| `require is not defined` | 把 run_code_unsafe 当 Node 用 | 只写页面 JS |

## 3. 已知 403 域名（别用 searchlight__web_read）

pubmed.ncbi.nlm.nih.gov、europepmc.org、pubs.acs.org、doi.org、sciencedirect.com、wikipedia.org（部分）、
chemrxiv.org、raw.githubusercontent.com（部分 404）。

替代：论文正文用 `academic__read_paper_content`；元数据用 `academic__get_paper_details` / `reference__search_by_doi`；
普通页面用 `playwright__browser_navigate` + `browser_snapshot`。

## 4. 慢工具清单（>10s，注意 50s 硬顶）

`academic__search_papers`、`academic__read_paper_content`、`cas-journal__*`（单次约 20s）、
`playwright__browser_click`（元素定位）、`searchlight__web_search_and_read`、`minimax__generate_image`。
一次只发一个，别把多个慢调用塞进同一轮；需要多个结果时用 `guard.py call` 串行跑。
