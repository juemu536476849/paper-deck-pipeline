---
name: zotero-word-cite
description: 直接在现有 Word 文档里把 [@条目键] 就地换成 Zotero 域代码（可选 GB/T 7714—2015 顺序编码/双语/姓名不大写/无 URL、DOI 等 CSL 样式），插图、表格、化学式上下标和版式一律不动；也支持从 Markdown 新建 docx。Use when the user asks 在 Word 里插 Zotero 引用、把已有 docx 的引注换成 Zotero 域、按国标 GB/T 7714 排版参考文献、批量把条目键变成正文引注与文献表、或要求"删掉一段后编号能跟着更新"的文档。
---

# Zotero → Word 引用（直接改 Word，域代码版）

**主路径是改现有文档，不是重新生成一份。** 给脚本一份已经排好版的 `.docx`，它在原地把
`[@条目键]` 换成真正的 Zotero 域，图片、表格、化学式上下标、页眉页脚、字体字号全部保持原样，
只在文末补一个文献表域。在装好 Zotero 插件的 Word 里点 **Refresh**，序号和文献表会跟着正文重排。

为什么这么做：Word 稿往往已经是最终排版，插图、表格、上下标、分节都在里面。从 Markdown 重建
一份新文档会把这些全部丢掉（见「故障排查 C」），只能得到一份没有图表的纯文字稿。

## 什么时候用

- 手里已经有一份 Word 稿，只想让引注变成能自动重排的 Zotero 域；
- 用户要求参考文献按 GB/T 7714（2015 或 2025、顺序编码 / 著者-出版年、双语与否）排；
- 用户之前抱怨"静态文本没法跟着改"，需要**域**而不是死文字。

不适用：只想导出 BibTeX/RIS（用 Zotero 本身）；目标文档是 LaTeX 或 PDF。

## 一条命令（推荐）

```powershell
# 路径按你实际的 skill 安装位置改；也可用 $env:PAPER_SKILL_ROOT 指到它
python "$env:PAPER_SKILL_ROOT\zotero-word-cite\scripts\zcite_docx.py" 论文.docx
python ...\zcite_docx.py 论文.docx -o 输出.docx
python ...\zcite_docx.py 论文.docx --drop-refs     # 先删掉旧的「参考文献」整节
python ...\zcite_docx.py 论文.docx --dry-run       # 只列出会替换哪些标记
python ...\zcite_docx.py 论文.docx --style gbt7714-2015-bilingual
```

默认另存为 `论文_cited.docx`，不覆盖原文件。

**稿件怎么标引注**：在 Word 正文里，把要引用的位置直接写成纯文本

```
……是静息态中还原程度最高的部分[@HJCLP2DQ]。
……候选结合位点集中在腰部[@N98FEPJ3; @RIEY75QS]。
```

`[@KEY]` 是纯文本即可，用什么字体、颜色、是否上标都不影响；脚本按段落内的字符位置定位，
替换时沿用该处原有的字符格式。KEY = Zotero 条目的 8 位 key。

前置条件：**Zotero 必须开着**（读 `127.0.0.1:23119` 的本地 API）；机器上有 `node`。

## 可选：从 Markdown 新建（没有现成 Word 稿时）

```powershell
python ...\zcite.py 稿件.md -o 论文.docx
python ...\zcite.py 稿件.md -o 论文.docx --static   # 纯文本，不写域
python ...\zcite.py 稿件.md --dry-run               # 只看排版结果
```

```markdown
# 论文标题
（可选：以「（」开头的第一行会排成副标题）

## 1  引言
正文段落，引用就写在原位[@L7VMVRE9]。多篇一起引[@L7VMVRE9; @DT8ERIVS]。
参考文献表由脚本生成，**不要手写**。
```

注意这条路只支持标题/正文，**不处理插图、表格和上下标**。稿子里有图表就别走这条。

- 条目键 = Zotero 条目的 8 位 key（条目列表右键 → 显示在「复制引用」里，或本地 API `format=csljson` 的 id 末段）。
- 引注顺序 = 正文出现顺序，编号自动分配。

## 样式

`styles.json` 里登记了几套，`--style` 传别名：

| 别名 | 说明 |
|---|---|
| `gbt7714-2015-bilingual` | GB/T 7714—2015 顺序编码、双语（中文「等」/英文「et al.」）、姓名不大写、无 URL/DOI |
| `gbt7714-2015` | 同上，id 指向 Zotero 官方 2015 numeric 样式 |

加新样式：把 `.csl` 放进 `assets/styles/`，在 `styles.json` 里补一条（`name` / `styleID` / `csl` / `lang`）。
`styleID` 必须和 `.csl` 里的 `<id>` 完全一致，否则 Word 里 Refresh 会找不到样式。

## 产出的 docx 里有什么

- 每处引注 = 一个 Word 域，指令 `ADDIN ZOTERO_ITEM CSL_CITATION {…}`（含 citationID / itemData / uris）
- 文末文献表 = `ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY`
- 文档变量 `ZOTERO_PREF_1..n` = Zotero 的 DocumentData（styleID、fieldType、sessionID、dataVersion 4）

这四项都和 Zotero 自己的实现一致（常量取自 `libzoteroWinWordIntegration.dll`）。

## 坑（都踩过）

1. **WPS 不行**。Zotero 只支持 MS Word / LibreOffice；WPS 里点 Refresh 改写不了。
   给 WPS 用户就用 `--static`，并说明这是静态文本。
2. **样式必须已装进 Zotero**：`.csl` 放到 `%USERPROFILE%\Zotero\styles\`，重启 Zotero 才生效。
3. **英文条目要填 language**（`en`），中文条目填 `zh`，否则双语样式的截断词会串。
4. 文档里的条目是 `itemData` 快照；条目在库里改了，要 Refresh 才会更新。
5. 路径里带中文时别用 `/integration/macWordCommand` 的 `document` 参数（会 500），传文件名即可。
6. **`--drop-refs` 会删到文末**。它从「参考文献」标题一直删到文档结束，所以那个标题必须确实在最后。
   手写的文献表本来就该整个换掉，但如果后面还有附录，先手动挪走再用这个开关。

---

## 故障排查（实战记录，按症状查）

这一节的问题都在真实稿件上复现过。每条给出**症状 → 成因 → 处理**。

### A. Refresh 后引注变成空/「?」，或条目丢失

**成因**：`item_ids()` 读 `~/Zotero/zotero.sqlite` 建 key→itemID 映射。若该文件不是活动库
（例如只剩旧壳、`items` 表 0 行），映射为空，脚本**静默**写成 `"id": 0`。域里的 `uris` 仍是完整的
`http://zotero.org/users/<库ID>/items/<KEY>`，但部分 Zotero 版本优先按 `id` 解析，就会失败。
现在脚本会在 stderr 打警告，不再静默。

**判断**：解压 docx 看 `word/document.xml`，搜 `CSL_CITATION`：

```bash
# 期望 "id":417 这类真实数字；如果是 0 就是这个问题
grep -o '"id":[0-9]*' word/document.xml | sort | uniq -c
```

**处理**：
1. 找 Zotero 的真实数据目录（启动参数 `-datadir`，或 设置 → 高级 → 文件和文件夹），把 `item_ids()` 的
   `src` 指过去，别用 `~` 猜。
2. 临时办法：生成后先在 Word 里点一次 Refresh，能解析就说明 `uris` 足够，不必改；解析不了再改库路径。

> 注意：`~/Zotero/zotero.sqlite` 存在 ≠ 是活动库。看 `items` 表行数，别看文件大小。

### B. 报「这些条目键在 Zotero 库里找不到」，但条目确实在

**成因**：`fetch_items()` 硬编码 `items/top?limit=100`，只取前 100 条顶层条目。库超过 100 条时，
第 101 条之后一律「找不到」。

**处理**：两种改法，任选其一：

```python
# 1) 按收藏夹取（推荐：键都在同一个 collection 时最稳）
url = f"{API}/collections/{COLLECTION_KEY}/items/top?format=csljson"

# 2) 分页
def fetch_all():
    out, start = {}, 0
    while True:
        page = _get(f"{API}/items/top?limit=100&start={start}&format=csljson")
        if not page:
            break
        for it in page:
            out[it["id"].split("/")[-1]] = it
        if len(page) < 100:
            break
        start += 100
    return out
```

### C. 插图、表格、化学式上下标全丢了

**成因**：这类损失只发生在 `zcite.py`（Markdown → 新建 docx）这条路上。它的 `parse_manuscript()`
只认 `#`/`##`/`###` 和副标题，其余行全部当正文段落：`![](fig.png)` 变成一行字面文本，
`| a | b |` 变成普通段落，`CO2` 也不会变下标。

**处理**：
1. **首选**：别重建，改用 `zcite_docx.py` 直接改已有的 Word 稿，这些内容一个都不会动。
2. 若确实要从零建稿，把 `zcite` 当**库**用，自己写 builder：

```python
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.environ["PAPER_SKILL_ROOT"], "zotero-word-cite", "scripts"))
import zcite as zc

style = zc.load_style("gbt7714-2015-bilingual")
items = zc.fetch_items()
fmt   = zc.run_citeproc(style, items, clusters, tempfile.mkdtemp())   # 先拿到排版结果
# 自己在引注位置插域：
zc.fld(p, "begin"); zc.instr(p, instr_text); zc.fld(p, "separate")
r = p.add_run(fmt["citations"][i]); r.font.superscript = True
zc.fld(p, "end")
# 文末：
zc.fld(p, "begin")
zc.instr(p, 'ADDIN ZOTERO_BIBL {"uncited":[],"omitted":[],"custom":[]} CSL_BIBLIOGRAPHY')
zc.fld(p, "separate")
# ... 逐条写 fmt["bibliography"] ...
zc.fld(last_par, "end")
zc.add_doc_vars(doc, json.dumps(doc_data))
```

要点：`begin/separate/end` 必须成对；`clusters` 的顺序必须和正文写入顺序**完全一致**，
建议先解析成 AST 再一次性收集，别边写边数。

### D. 编号和手写的「文献 [1]」「表 1 的序号」对不上

**成因**：顺序编码制按**正文首次出现**重排，与稿件原有的手写编号无关。原稿里第一个引的可能是第 8 条，
它就变成 [1]，后面全部顺移。

**处理**：
1. 用 `--drop-refs` 删掉手写的参考文献表，交给 `ZOTERO_BIBL` 域生成。
2. 正文若有「表 1 编号」这类序号列，按`key → 新编号`重排，**并同步调整行序**，否则读者对不上。
   注意 `zcite_docx.py` 只管引注，不碰表格，这一步要自己改。
3. 匹配条目时**按「第一作者 family + 年份」**，不要只按姓氏。同一作者常出现在多篇里
   （例：Lukoyanov 既是 Badding 文的第二作者，又是一篇独立论文的第一作者，只按姓氏会把两篇串号）。

### E. 多篇合引只剩第一篇

**成因**：从别的引用格式（如 `[1, 作者, "标题"]`）批量转 `[@key]` 时，正则捕获组取错。
`re.search(r"\[(\d{1,2}),\s*[^\]]*\]")` 的 `group(1)` 只是开头的编号，不含后面的条目。

**处理**：取整段再拆：

```python
body = m.group(0)[1:-1]                       # 去掉两端方括号
nums = re.findall(r"(?:^|;\s*)(\d{1,2}),", body)
```

转换后必须核对**每个 key 的出现次数**与原稿一致，别只看「共转换 N 处」。

### F. `citeproc 失败` / `node: command not found`

**成因**：`run_citeproc()` 用 `subprocess.run(["node", ...])`，依赖 PATH 里有 `node`。受限环境
（沙箱、精简 PATH）里 Python 子进程可能找不到。

**处理**：先 `node --version` 确认；不行就把 node 绝对路径加进 `PATH`，或把 `zcite.py` 里的
`"node"` 改成绝对路径。

### G. PowerShell 调本地 API 报「发送请求时出错」

**成因**：`Invoke-RestMethod` 会走系统代理，回环地址被代理掉。

**处理**：本机地址别走代理。用 `curl.exe`：

```powershell
curl.exe -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?format=csljson"
```

或用 Python 的 `urllib`（`zcite.py` 内部就是 urllib，不受影响）。**不要**用浏览器访问 23119——
Zotero 的本地 API 会拒绝浏览器请求（返回 `Request not allowed`）。

### H. 换了脚本后域错位、段落字体变了

**成因**：`zcite_docx.py` 是按 run（Word 里一段连续同格式文字）拆分的。如果同一个 `[@KEY]`
被 Word 拆到多个 run 里（比如中途改过字体），拆分点会落在意料之外。

**处理**：脚本已按"先拆右边界再拆左边界"处理，并会打印「成功替换 M/N 处」。M < N 说明有段落没换掉，
回头看那段是不是有域代码、批注、或者标记被拆得特别碎——把那段标记删掉重打一次纯文本即可。

---

## 交付前核查清单

生成完不要只看「已保存」，逐项过一遍：

| 检查项 | 期望 | 怎么查 |
|---|---|---|
| CITATION 域数 | 等于正文引注处数 | 数 `ADDIN ZOTERO_ITEM CSL_CITATION` |
| BIBL 域 | 恰好 1 个 | 数 `ADDIN ZOTERO_BIBL` |
| 域结构 | begin = separate = end | 数三种 `w:fldCharType` |
| 文档变量 | `ZOTERO_PREF_1..n` 存在 | 读 `doc.settings.element.xml` |
| 条目 id | 非 0（见症状 A） | 见上 |
| 旧标记残留 | 0 处 `[@` | 搜 `\[@` |
| 图片/表格数 | 与改之前相同 | 数 `inline_shapes` 和 `tables` |
| 上下标数 | 下标不变，上标只多出引注数 | 数 `w:vertAlign` |
| 表序号 | 与正文编号一致 | 对照表里第一列与 `[@key]` 的新编号 |

化学式多的稿子，改完再抽查 `N2`、`Fe3+`、`mol-1` 有没有被误伤。

一个可直接复用的核查脚本见 `references/verify.md`。
