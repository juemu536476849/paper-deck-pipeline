---
name: docx-style-retypeset
description: 用固定样式集重排 Word 论文/报告：把自带模版的 styles.xml 整段覆盖对方文档、按角色把段落映射到模版样式、清掉手工字体字号颜色，再用脚本做机器核验（样式来源、非法 pStyle、残留直接格式、图表数量、标题缩进一致性）。Use when the user asks 按模版重排 Word、用这个样式集覆盖论文样式、统一论文排版、套用论文排版规范、retypeset a .docx with a template style set、apply a Word styles.xml to an existing thesis/report.
---

# 按样式集重排 Word 文档

目标：把一份「靠手工字体字号堆出来」的 docx，改成**只靠样式说话**的 docx——
样式集来自本 skill 自带的模版，正文/标题/图表题/文献条目各自套对应样式，
run 里不留 `rFonts`/`sz`/`color` 之类的直接格式。

产物要求：样式集与模版**逐字节一致**（只允许补一个表格样式），页面设置不动（除非重算图表宽度），
分页行为由样式的 keepNext 决定，不去人为断开。

## 0. 先读这一页：本 skill 的资产

| 路径 | 是什么 |
|---|---|
| `assets/style-template.docx` | **模版本体**。含 12 个样式 + A4 页面设置 + 首页「本模版排版规范（AI 使用前必读）」说明页。它就是用户认可的排版规范，2 页说明可直接删。 |
| `scripts/retypeset.py` | 通用重排脚本，三个子命令 `dump` / `apply` / `verify` |
| `references/rules.md` | 说明页那 13 条规范的纯文本版（读这个比解 docx 便宜） |
| `references/rules.example.json` | 角色规则的 JSON 写法示例，需要改判定时复制过去改 |

**权威顺序**：`assets/style-template.docx` 里的 `word/styles.xml` > 说明页条文 > `references/rules.md`。

## 1. 三步走

```bash
# skill 目录按你的实际安装位置；也可用 PAPER_SKILL_ROOT 指到它
S="${PAPER_SKILL_ROOT%%:*}/docx-style-retypeset"
T=$S/assets/style-template.docx

# ① 只看分类，不写文件。角色判错就在这一步改规则，别急着 apply
python $S/scripts/retypeset.py dump --input 论文.docx

# ② 重排（源文件不动，另存新文件）
python $S/scripts/retypeset.py apply --template $T \
        --input 论文.docx --output 论文_模版样式版.docx

# ③ 机器核验，全 OK 再看渲染
python $S/scripts/retypeset.py verify --template $T \
        --input 论文.docx --output 论文_模版样式版.docx
```

`dump` 输出形如 `#  role  style  text`；默认规则覆盖中文论文常见结构：
题目（第一段）→ `Title`；`摘要`/`参考文献`/`目录`/`致谢`/`附录` 与 `1 引言` 这类编号题 → `heading 1`；
`2.1 xxx` → `heading 2`；`图 1 …`/`表 1 …` → `caption`；`[1] …` → `参考文献`；纯图片段 → 居中；
其余 → `Normal`（不写 `pStyle`）；纯空段删除。

`verify` 会逐条打 OK/FAIL：XML 可解析、模版样式全保留、只新增 TableGrid、模版样式逐个一致、
docDefaults 一致、pStyle 全合法、正文无残留直接格式、表格单元格只有字号/加粗/上下标、
没用字符单位首行缩进、一级/二级标题有效缩进相同且没被段落覆盖、tbl/drawing 数量与源一致、
stylesWithEffects 已移除。**FAIL 必须处理，不要靠肉眼放行。**

## 2. 渲染目检（verify 只管结构，不管长相）

渲染用宿主自带的 LibreOffice Kit（路径随宿主而异，**自己探测，不要写死**）：

```bash
# ① 找 node：优先系统 PATH，其次宿主自带运行时
NODE="$(command -v node || true)"
[ -z "$NODE" ] && NODE="$(ls -d "$HOME"/*/resources/runtime/*/dependencies/node/bin/node.exe 2>/dev/null | head -1)"

# ② 找 libreoffice-kit 的 cli.js：在宿主的 node_modules 里搜
KIT="$(find "$HOME" -path '*libreoffice-kit/lib/cli.js' 2>/dev/null | head -1)"

# ③ 渲染（--output-dir 的父目录必须存在，且给个新目录名）
"$NODE" "$KIT" render --input 论文_模版样式版.docx --output-dir _render/out1
```

- 宿主没有内置 kit 时，退回 LibreOffice 自带命令：`soffice --headless --convert-to pdf --outdir _render 论文_模版样式版.docx`，
  再用 PDF → PNG 渲染（见主 skill 的 `scripts/render_pdf.py`）。
- 两条路都拿不到渲染结果时，**如实说明「这一步没做成」**，不许拿「结构校验通过」冒充「排版目检通过」。

- `--output-dir` 的父目录必须存在，且给个**新目录名**，否则报 ENOENT。
- 返回 JSON：`pageCount`、每页 png、`missingFonts`（必须为空）。
- 目检只看这几处，别整本翻：首页题目/摘要/一级标题、每张表所在页（有没有跨页断行）、
  每张图所在页（图注是否居中无缩进）、参考文献首页（悬挂缩进 + 行距）。
- 页底空白、参考文献整体挪页是 `keepNext` 的正常结果，**不要**为此删段或加空行。

## 3. 十三条硬约束（详情见 references/rules.md）

1. 样式集是唯一格式来源，整段替换对方 `styles.xml`，不留对方样式定义。
2. 段落只用样式，run 里不许有 `rFonts`/`sz`/`szCs`/`color`/`i`/`kern`；唯一例外 `vertAlign`（上下标）。
3. `heading 1`：黑体 16pt 粗、1.2 倍行距、段前后 10.5pt、首行缩进 480、keepNext。
4. `heading 2`：黑体 12pt、1.2 倍行距、段前后 6pt、首行缩进 480，**与一级标题完全相同**。
5. 缩进用绝对值 `w:firstLine="480"`，不用 `firstLineChars`（字符单位随字号折算，16pt 标题会变 640）。
6. `Normal`：宋体/TNR 12pt、1.2 倍行距、段前后 6pt、首行缩进 480、两端对齐。
7. `caption`：10pt 黑体，但样式本身没写居中/缩进 → **每个图注表题段落都要显式加「居中 + firstLine 0」**。
8. `参考文献`：10.5pt、单倍行距、悬挂缩进 2 字符、左对齐。
9. 表格样式 `Table Grid`：9pt、表头加粗、单元格左对齐、边距上下 0 / 左右 108、表宽 ≤ 9072 twips。
10. 页面 A4，上下 2.30 cm / 左右 2.50 cm，版心 9072 twips（16.0 cm）。
11. 分页空白来自 keepNext，属正常。
12. 保存前清：纯空段落、`word/stylesWithEffects.xml`（含 rels 与 Content_Types 引用）、残留手工格式。
13. 交付前跑 `verify` + 渲染目检。

## 4. 这套流程踩过的坑（照抄即可避免）

- **样式 id 是任意字符串**（本模版是 `1`/`2`/`3`/`4`/`5`/`7`/`9`）。规则里写样式**名**（`Title`、`heading 2`、
  `参考文献`），脚本用 `w:name` 解析成 id；直接写 `pStyle val="Title"` 而模版 id 是 `5`，引用就废了，
  Word 会当默认样式渲染而 LibreOffice 可能照样好看——两边不一致，最难查。
- **`heading 2` 的缩进有两种坑**：老模版自带 `firstLine=643`（2 字符×16pt 折算），必须在样式或段落里压回
  480；本模版已写成 480，段落就**不要**再写 `firstLine="0"`，否则二级标题比一级标题少缩 2 字符。
  `verify` 的「一级/二级标题首行缩进一致」就是查这个。
- **`caption` 继承 `Normal` 的缩进和两端对齐**，不补 `jc=center` + `ind firstLine=0` 就会变成缩进的左对齐块。
- **表格边框靠 `Table Grid`**：模版没有这个样式时，源文档 `tblStyle="TableGrid"` 会全部失效、边框消失。
  `apply` 检测到缺就补一个（`basedOn` 取模版里的 Normal Table）。
- **表格单元格不要两端对齐**：窄列会被拉成"字距很大的稀疏行"，改 `jc=left`。
- **表宽/图宽是按版心算的**：本例表宽 9072、图宽 15.2 cm，正好等于版心。若改页边距，必须同步
  重算列宽和等比缩图，否则溢出。所以默认**不动页面设置**。
- **`stylesWithEffects.xml`** 是旧样式副本，不删会在某些 Word 版本里把旧样式又拽回来。
- **样式里可能残留 `hangingChars`**（本模版「参考文献」是 `hanging=643` + `hangingChars=200`）。
  Word 优先按字符解释，视觉≈2 字符，可接受；`verify` 只会打 INFO，不判 FAIL。
- **LibreOffice 渲染缺字体**（`missingFonts` 非空）说明样式里的字体名本机没有；中文常见坑是
  `宋体`/`黑体` 在 Linux 上缺，Windows 上正常。

## 5. 改判定规则

`references/rules.example.json` 是完整格式：顶层可覆盖 `table_font_half_points`、
`table_header_bold`、`table_cell_jc`、`drop_empty_paragraphs`、`strip_runs`、`default`、`roles`；
`roles` 是有序列表，命中即停，每条支持 `index`/`text_equals`/`regex`/`max_len`/`drawing_only`/`empty`
六个匹配键，属性键为 `style`（样式名）/`center`/`no_indent`/`keep_next`。

给了 `roles` 就整套替换内置规则（不做合并），所以复制示例再删改最稳。

## 6. 交付该说清什么

- 哪个文件是成品、原件是否动过（本流程永不改源文件）。
- 样式集来自哪、是否逐字节一致、补了哪个样式（只应有 Table Grid）。
- 页面设置是否改动（默认没动，并说明为什么不动）。
- `verify` 结果 + 渲染页数与 missingFonts。
- 已知的正常分页空白。
