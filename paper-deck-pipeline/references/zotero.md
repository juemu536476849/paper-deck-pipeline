# S1.5 / S5 Zotero：导入、核验、引注

## 0. 前置

- Zotero 客户端：从 <https://www.zotero.org/download/> 装（Windows / macOS / Linux）；装完先启动一次，让它建库
- 数据目录：默认 `~/Zotero`（Windows `%USERPROFILE%\Zotero`）；**换过目录的，启动必须带 `-datadir "<ZOTERO_DATADIR>"`**
  （本 skill 读取附件时用这个变量定位 `storage/<key>/*.pdf`）
- 本地 API：`http://127.0.0.1:23119`，**只用 curl 访问，不要用浏览器**（会被拒：`Request not allowed`）

```bash
curl.exe -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?limit=100&format=csljson"
curl.exe -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/collections"
```

## 1. 五连导入

```
① create_collection   {"name":"<课程或主题>"}          # 参数名是 name，不是 collection_name
   子分类再加 parent 字段
② create_item         {"item_type":"journalArticle","fields":{...},"creators":[...],"collections":["<KEY>"]}
③ add_attachment      {"item_key":"<KEY>","file_path":"<绝对路径>","title":"Full Text PDF"}
④ add_to_collection   {"item_key":"<KEY>","collection_key":"<KEY>"}   # 建 item 时没带 collections 才需要
⑤ get_children        {"key":"<KEY>"}                  # 核验附件真的在
```

### 字段映射（journalArticle）

```
title / publicationTitle / date / volume / issue / pages / DOI / url / abstractNote / language
```

- `language`：中文条目填 `zh`，英文填 `en`。这个字段错了会影响 CSL 的「等/et al.」和大小写。
- `creators`：中文作者 `firstName: ""` + 全名放 `lastName`；英文按 Given/Family。

### 参数名陷阱（最易错）

| 工具 | 正确参数 |
|---|---|
| `create_collection` | `name`（**不是** `collection_name`） |
| `create_item` | `item_type` |
| `add_attachment` | `item_key` + `file_path` + `title` |
| `add_to_collection` | `item_key` + `collection_key` |
| `get_children` / `get_item` | `key` |

## 2. 核验

- `get_children` 返回里必须有 `content_type: "application/pdf"` 的附件，且 `filename` 以 `.pdf` 结尾。
- 条目数 = 文献数；缺附件的那篇不算导入成功。
- 写 `04_zotero_logs/zotero_import_manifest.md`：

```
| # | 条目key | 文献 | 类型 | 年份 | PDF附件key | 本地PDF | 状态 |
```

## 3. 常见修正

**作者名颠倒**：根因是 `split_name` 假定「名 姓」。修法：
1. 逐条 `get_item`；
2. 对照**原文题名页**（不是外部检索）确认顺序；
3. `update_item` 只改 `creators`，别整条覆盖；
4. 复读确认。

中文条目 `firstName` 留空、全名进 `lastName`；个别条目还需要补 editor、改 itemType。

**重复条目**：同 DOI / 同题名合并，保留附件齐全的那条，在 manifest 里记「合并自 X」。

**PDF 与条目对不上**：按 `key + 题名 + PDF` 三方对齐；对不上就写勘误，别硬绑。

## 4. 引注（S5）

### 正文只写标记

```
……已有研究指出砌筑工艺在明代中期成熟[@ABCD1234]……
```

- KEY 是 Zotero 的 8 位条目 key。
- **一处尽量只引一篇**；能拆成两句就各引一篇，不写 `[@A; @B]` 堆在一处。
- 确需并引时最多两条，**写成一个 `[@A; @B]` 标记**（分号在同一方括号内），渲染成 `[2,3]`；写成 `[@A][@B]` 会生成两处独立引注、渲染出 `[2][3]`，属不合格。并列引注应只占少数。
- 图注同样写 `[@KEY]`：`图1 一句话[@KEY]`，生成后必须是 Zotero 上标域，一处只引一篇；手打 `[1]` 一律不合格。

### 生成域

```bash
python "<SKILL_DIR>/../zotero-word-cite/scripts/zcite_docx.py" 论文_raw.docx \
  -o 论文_zotero.docx --style gbt7714-2015-bilingual
```

> `gbt7714-2015-bilingual` 就是 Zotero 样式 **`GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）`**
> （`styles.json` 里登记的 styleID 与同名 CSL 文件都在），用户不指定样式时**一律用它**：
> 上标 `[n]`、每条单行、无英文行、无 URL/DOI、姓名不大写。

- 产物是**真正的 Word 域**：每处引注是 `ADDIN ZOTERO_ITEM CSL_CITATION {...}` 五个 run
  （begin / instrText / separate / 结果 / end），文末一个 `ADDIN ZOTERO_BIBL ... CSL_BIBLIOGRAPHY`，
  外加文档变量 `ZOTERO_PREF_1..n`。
- 引注**强制上标**（脚本会写 `w:vertAlign w:val="superscript"`），图注段落里的引注也一样。
- 需要：Zotero 在跑 + PATH 有 `node`。
- 选项：`--dry-run` 只列标记不生成；`--static` 出纯文本（WPS 用户）；`--drop-refs` 从「参考文献」删到文末。

### 四个交付指标（缺一不可）

```python
x = zipfile.ZipFile(out).read("word/document.xml").decode("utf8")
x.count("CSL_CITATION")            # == 引注处数
x.count("CSL_BIBLIOGRAPHY")        # == 1
x.count('fldCharType="begin"')     # == separate == end
x.count("[@")                      # == 0
```

外加 `id != 0`：`grep -o '"id":[0-9]*'` 看有没有 `"id":0`——`item_ids()` 读的是 `~/Zotero/zotero.sqlite`，
活动库不是那个会静默降级成 0。

## 5. 已知坑

| 症状 | 原因 | 处理 |
|---|---|---|
| 引注全是占位符 `{{SECRET_xxx}}` | 输入里混了占位符 | `--dry-run` 先查，正则 `^[A-Z0-9]{8}$` 校验每个 key |
| 某几条「找不到」 | `fetch_items()` 硬编码 `limit=100` | 文献超 100 条要分批，或先精简库 |
| Word 里编号不变 | 域没刷新 | 在 Word 里 Ctrl+A → F9；WPS 不支持，改用 `--static` |
| 参考文献未悬挂对齐 | Zotero 写了直接 `w:ind`/`w:jc` | 后处理删直接格式，套命名样式，并把样式写回母版 |
| 摘要/关键词加粗丢了 | zcite 丢自定义字符样式 | postprocess 用 `ensure_label_style` 补回 `BoldLabel` |
| `tempfile.mkdtemp()` 报不可写 | 沙箱 | 改到项目内 `build/tmpzcite` |
| 中文路径传 `document` 参数报 500 | 编码 | 用相对路径或先 cd 到目录 |
