# S1 检索：拿到 PDF 才算数

## 关键认知（来自真实会话考古）

- **`academic__search_papers` 不是主路径**。历史上试过 6 种参数组合（`year_from` / `document_type` / `max_results`、
  `platform=CNKI|IEEE` / `start_year` / `limit`）都没产出可用结果。只在需要 CNKI 中文独家内容时试一次，**失败立即切换**，不要反复调参。
- 真正跑通的两条链路是：**Europe PMC REST**（英文）+ **playwright 巡站**（中文）。
- 出版社站点普遍被 Cloudflare 挡（实测结论：「PMC PoW 可用，出版社 Cloudflare 不可用」），别硬啃，改走 OA 全文。

## 检索矩阵

| 场景 | 手段 | 具体做法 |
|---|---|---|
| 英文主力 | Europe PMC REST | `https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=...&format=json&resultType=core&pageSize=100` |
| 扩池 | 期刊白名单 + OA | `JOURNAL:"刊名" OR ...` + `OPEN_ACCESS:y` + `sort=CITED desc` |
| 全文 | PMC OAI | `GetRecord&metadataPrefix=pmc` → JATS XML → 纯文本 |
| 中文 | playwright 巡站 | 史语所集刊 / 国博 / 国家哲学社会科学文献中心 / 故宫学术季刊；`searchlight__web_read` 兜底 |
| 中文反查 | OpenAlex | 已知题名查 DOI 与元数据 |
| 已知 DOI | `reference__search_by_doi` | 补全元数据，再进 Zotero |
| 分区 | 本地白名单 + `cas-journal__search_journal` | 复核一区/二区 |
| 网页正文 | 一律走 MCP | `searchlight__web_read`；不用 harness 自带 web_fetch（工作区规则） |

### Europe PMC 查询模板

```
({主题词}) AND (FIRST_PDATE:[2021-01-01 TO 2026-12-31]) AND SRC:MED
```

- 主题词用「对象 + 方法 + 材料」三段组合，别用整句。
- 年份下界来自契约 `requirements.minYear`。
- `pageSize=100`，翻页用 `cursorMark`。
- 加 `OPEN_ACCESS:y` 只留能拿全文的，能省掉一半无效下载。

### 中文巡站要点

- 优先 `site:` 限定 + `filetype:pdf`，例如 `site:ncpssd.cn <中文主题词>`、`<中文期刊名> <中文主题词> filetype:pdf`。
- 台港与文博类刊物（史语所集刊、故宫学术季刊等）是「中文文献占一半」的达标利器。
- 遇到 403 黑名单域名（pubmed / europepmc 网页版 / pubs.acs.org / doi.org / sciencedirect / wikipedia）
  不要用 `web_read` 硬啃，改 `academic__get_paper_details` / `reference__search_by_doi` / playwright。

## 候选池台账

`meta/candidates.json`，每条字段固定：

```json
{
  "themes": ["..."],
  "title": "...",
  "journal": "...",
  "year": 2023,
  "doi": "...",
  "pmid": "...",
  "pmcid": "PMC1234567",
  "oa": true,
  "journal_tier": "一区",
  "cited": 42,
  "authors": ["..."],
  "pubtype": "research"
}
```

终选 `meta/final_selection.json`：`{pmcid, doi, tier, sec}`，`sec` 指明这篇主要支撑哪一节。

中枢台账 `meta/literature_list.csv` 13 列，至少含：
`# / 题名 / 作者 / 年份 / 期刊 / 分区 / DOI / PMCID / PDF文件名 / Zotero条目key / PDF附件key / 用途章节 / 状态`

## PDF 下载

### 统一命令（工作区铁律，不改全局代理）

```bash
curl.exe -x socks5h://<代理主机>:<代理端口> -L -C - --retry 5 --retry-delay 2 -o "<目标文件>" "<URL>"
```

- 需要走代理时加 `-x socks5h://<代理主机>:<代理端口>`（`socks5h` 让 DNS 也走代理）；
  直连环境就去掉 `-x` 这一段，其余参数不变。
- `-C -` 断点续传；`-L` 跟随跳转；失败重试 5 次。
- **禁止修改任何全局代理或环境变量**——代理只能加在这一条命令上。

### PMC 的 PoW 拦截

PMC 有 "Preparing to download" 的人机验证页，curl 拿到的不是 PDF。处理：
- 用 playwright（msedge 持久 profile）+ `expect_download` 触发下载；
- 兜底：`fetch` 拿 base64 再落地；
- 落地后必须校验文件头是 `%PDF-`，不是就当失败。

### 2026-11 实测：四条 PMC 直链全部失效（别再浪费时间）

| 通道 | 结果 |
|---|---|
| `europepmc.org/articles/PMCxxx?pdf=render` | 403 + "Enable JavaScript and cookies" |
| `europepmc.org/backend/ptpmcrender.fcgi?accid=PMCxxx&blobtype=pdf` | 403 |
| `ncbi.nlm.nih.gov/pmc/articles/PMCxxx/pdf/` | 200 但正文是 HTML |
| `ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id=PMCxxx` | 404（OA 接口已退役） |

**仍可用的两条**：
1. `https://www.ebi.ac.uk/europepmc/webservices/rest/PMCxxx/fullTextXML` → 200，纯 JATS XML（实测 113 KB），够做精读摘要与引文核对，但没有图。
2. Zotero 库里已有附件时，直接 `zotero__get_children` 拿 `attachmentKey`，从 `$ZOTERO_DATADIR/storage/<key>/*.pdf` 复制——**有库就别下载**，这是最稳的一条。

其余来源的直连顺序见下方「换源顺序」。

### 命名与体检

- 命名：`%02d_作者年_PMCID.pdf`，例 `03_Campbell2021_PMC8123456.pdf`。
- 断点续跑：已存在且 `size > 100000` 视为已下载。
- 体检三条全过才算 OK：页数 ≥3、前 3 页字符数 >1500、标题前 6 个词能在正文命中。
- 换源顺序：Met 出版物 → Springer OA / OpenAlex best_oa → archive.org（直连与代理各试一次）→ scholarspace bitstream。

## 出门门槛（不达标不许进 S2）

1. 有效文献数 ≥ `requirements.paperCount`；
2. 每篇 `year >= requirements.minYear`（若设了下界）；
3. 每篇有本地 PDF 且通过体检；
4. 中文占比满足契约；
5. 每篇有分区或至少 `journal` + `doi`，能进 Zotero。

任一不达标：先补检，补齐后把缺口如实写进交付说明，**不许拿「找不到」凑数换一篇不相关的**。

## 检索记录

把查询式、命中数、最终采用数写进 `04_zotero_logs/检索记录.md`，方便复现与写方法学说明。
