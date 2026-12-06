# S5 Word：样式真源与构建链

## 0. 唯一真源

母版（`$PAPER_TEMPLATE_DOCX` 指向的 .docx，或工作区里那份 `模版*.docx`）的 `word/styles.xml` 就是规范。
母版文件里通常附有《本模版排版规范（AI 使用前必读）》说明页，读它，别自己发明。

下表是常见中文学术母版的**实测参考值**，**以你手上母版的实际值为准**（用 `docx-style-retypeset` 的 `verify` 直接读出来）：

| 样式 | 关键属性 |
|---|---|
| 页面 | A4 21.0×29.7 cm，上下 2.30 cm、左右 2.50 cm，版心 9072 twips（16.0 cm） |
| `Normal` | ascii/hAnsi=Times New Roman，eastAsia=宋体，12 pt；`spacing before=120 after=120 line=288 auto`；`ind firstLine=480`；两端对齐 |
| `Heading 1` | 16 pt 加粗；before/after=210；line=288；firstLine=480；左对齐；keepNext/keepLines |
| `Heading 2` | 12 pt；before/after=120；firstLine=480；keepNext |
| `Caption` | 10 pt；**无 ind/spacing → 必须显式居中 + firstLine=0** |
| `Title` | TNR/宋体 19 pt 加粗；居中；firstLine=0；after=120 |
| `参考文献` | 10.5 pt；`left=480 hanging=480`（24 pt，固定磅值）+ 制表位 480；**条目编号后用 `<w:tab/>`，不用空格**；`hangingChars` 等字符单位必须为 0；before=0 after=60 line=360 auto（1.5 倍）；左对齐 |
| 字符样式 `加粗标签` | styleId `BoldLabel`，rPr 仅 `<w:b/><w:bCs/>` |

## 1. 六条硬约束

1. **禁止 run 级直接格式**：不许 `rFonts` / `sz` / `szCs` / `color` / `i` / `kern`。
   唯一例外：`w:vertAlign`（上下标）。
2. **加粗只靠样式**：用 `BoldLabel` 字符样式，不许 `run.bold = True`（会让 verify 直接失败）。
3. **缩进一律绝对值**：`w:ind w:firstLine="480"`，不许 `firstLineChars`。
4. **表格**：Table Grid 样式、单元格 9 pt、表头加粗、左对齐、边距上下 0 / 左右 108 twips、表宽 ≤9072 twips。
5. **保存前清理**：纯空段落、`word/stylesWithEffects.xml` 及其在 `document.xml.rels` 与 `[Content_Types].xml` 的引用、
   残留手工字体字号。
6. **不改页面设置**：改了就得分页重算图宽表宽。

## 2. 风格口径覆盖（重要）

母版原定的标题字体可能是黑体，本流水线的口径是**全文宋体 + Times New Roman 黑色**。
做法：**不改原模版**，在 `05_tools/` 里生成副本 `模版_宋体.docx`，
`build_paper.py` 每次运行都会按当前母版重新生成这个副本（幂等，可覆盖）。
母版若来自 skill 自带的 `assets/模版_占位.docx`（只读区），副本改落在输出目录旁，不往 `assets/` 里写。
把 heading1/2/caption 的 `rFonts` 改为：

```xml
w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体" w:cs="Times New Roman"
```

`scripts/build_paper.py --template` 指向原模版时会自动做这个 patch 并把副本写到 `05_tools/`。

## 3. 构建链

```
07_课程论文/源稿.md
  └─ build_paper.py            → 课程论文_raw.docx
  └─ zcite_docx.py             → 课程论文_zotero.docx      （Zotero 域 + 文献表）
  └─ postprocess_paper.py      → 课程论文_样式版.docx      （剥直接格式、文献表套样式、补 BoldLabel）
  └─ retypeset.py verify       → 校验样式与母版逐字节一致
  └─ 导出 PDF（WPS COM / libreoffice-kit）
  └─ render_pdf.py             → 逐页 PNG 目检
```

一键（用 `set -e` 串起来，任一失败即停）：

```bash
set -e
S="<skill 目录>/scripts"          # 例：~/.dsh/skills/paper-deck-pipeline/scripts

# 1 md → docx（母版先复制到 05_tools/模版_源.docx，原件不动）
python "$S/build_paper.py" --md 07_课程论文/课程论文_源稿.md \
    --template 05_tools/模版_源.docx \
    --out 07_课程论文/课程论文_raw.docx \
    --fig-dir 08_论文插图 --fig-width 12

# 2 就地把 [@KEY] 换成 Zotero 域（这一步会写进直接格式，必须跟 3）
#    --style 默认就是 gbt7714-2015-bilingual，它指向 Zotero 样式
#    「GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）」：上标 [n]、每条单行、
#    题名后 [J]/[M]、刊名「刊名，年，卷（期）：页码」、姓名不大写、无 URL/DOI、第 4 位作者起「等」。
#    用户不指定样式时不要换别名；换样式等于换交付格式，必须先问。
python "<zotero-word-cite>/scripts/zcite_docx.py" 07_课程论文/课程论文_raw.docx \
    -o 07_课程论文/课程论文_zotero.docx --style gbt7714-2015-bilingual

# 3 剥直接格式 + 文献表套「参考文献」样式 + 补「加粗标签」
python "$S/postprocess_paper.py" 07_课程论文/课程论文_zotero.docx \
    -o 07_课程论文/课程论文_样式版.docx

# 4 体检（12 项硬指标）
python "$S/verify_docx.py" 07_课程论文/课程论文_样式版.docx \
    --template 05_tools/模版_宋体.docx --target 1200
```

**为什么第 3 步不能省**：zcite 会给「参考文献」标题和每条文献写入 `rFonts`/`b`/`sz` 直接格式（实测 4 处），并留下 1 个只含 `w:br` 的空段；文献条目也不会自动挂上「参考文献」段落样式。跳过它，`verify_docx.py` 必然 FAIL 两项。

它还会把「参考文献」样式统一成固定磅值悬挂（左缩进=悬挂=24pt、制表位 24pt），并把每条 `[n]` 后面的空格换成制表符；母版若残留 `hangingChars` 也在这里清掉。母版本身请先用 `python "$S/fix_ref_indent.py" 05_tools/模版_宋体.docx --style-only` 过一遍。

## 4. 源稿 md 的约定

```
# 论文标题                      ← Title 样式
姓名 学号                        ← Normal 居中 firstLine=0
**摘要** 这里是摘要正文。         ← Normal + BoldLabel 标签 + 空格（不是冒号）
**关键词** 关键词一 关键词二 关键词三   ← 同上

## 第一节标题                     ← Heading 1
正文段落……

![图1 图注文字](08_论文插图/f01.png)
图1 图注文字[@KEY]                ← Caption，居中，firstLine=0
```

- 空行分块，一个块一段。
- 图片块下一行必须紧跟图注块（`^图\d` 识别）。
- 正文里的 `**加粗**` 会转成 `BoldLabel` 运行，但**尽量少用**，学术正文不需要强调。
- 公式：留 `$latex$` 或不写；需要原生 OMML 时另跑 mathfix（见 §7）。

## 5. 导出 PDF

```python
# WPS MCP（实测参数，2026-11；踩过才知道的那种）
wps__wps_documents {"params":{"component":"writer","operation":"open","file_path":"<abs docx>"}}
wps__wps_documents {"params":{"component":"writer","operation":"export_pdf",
                              "document":"<已打开的 docx 全路径>",
                              "file_path":"<输出 abs pdf>","overwrite":true}}
wps__wps_documents {"params":{"component":"writer","operation":"close",
                              "document":"<abs docx>","save_changes":false}}
```

三个坑：
- 参数必须整体塞进 `params`，平铺会被丢弃。
- `export_pdf` 里 `file_path` 是**输出 PDF 路径**，被导出的文档要用 `document` 指定；两者搞反会报 `Supported output extensions: .pdf`。
- 重复 `open` 会报 `The document is already open; use its full_name`——直接跳到 `export_pdf` 即可。

导出完**必须 `close`**（`save_changes:false`）。不关会在交付目录留下 `~$xxx.docx` 锁文件，用户打开时会看到「文件已被占用」，质检也会把它当成脏文件。

或 harness 自带 LibreOffice Kit：

```bash
node <DSH>/.../@deepseek-ai/libreoffice-kit/lib/cli.js convert --input x.docx --output-dir out/
```

## 6. 目检

```bash
python scripts/render_pdf.py 07_课程论文/课程论文_定稿.pdf --out .tmp_render --dpi 110
```

逐页看：
- 标题是不是宋体加粗、没有黑体残留
- 图注是否居中、首行无缩进
- 参考文献悬挂对齐：左缩进 = 悬挂 = 24pt、制表位 24pt、`[n]` 后是制表符（`python scripts/fix_ref_indent.py 定稿.docx --check`）
- 有没有表格跨页断行、缺字体方框
- 摘要/关键词标签是否加粗且后面是空格

## 7. 公式（按需）

有化学式或数学式时：
- 上下标用 `w:vertAlign`，化学式用 `chem-formula-format` 的 `chemformat.py --check` 校验
- LaTeX 转原生 OMML，不用图片、不用域
- 转换时**跳过** `[@KEY]` 与 `w:fldChar`/`w:instrText`，别把引注搅坏
- 转完统计 residual：不应再有 unicode 上下标字符

## 8. 故障表

| 症状 | 原因 | 处理 |
|---|---|---|
| verify 报直接格式 | 某处 `run.bold=True` 或手写字体 | 删，改样式 |
| 参考文献没缩进 | Zotero 写了 `w:ind` | postprocess 剥掉再套样式 |
| 摘要标签没加粗 | zcite 丢了字符样式 | `ensure_label_style` 补回 |
| 多出一页空白 | 「参考文献」标题设了 `page_break_before` | 改 false |
| 图注不居中 | Caption 样式无 alignment | 段级显式居中 + firstLine=0 |
| 中文路径报 500 | 编码 | 用相对路径 |
| PDF 缺字体 | 目标机无该字体 | 全部换成宋体/TNR |
