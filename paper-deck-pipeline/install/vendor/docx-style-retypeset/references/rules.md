# 论文排版规范（13 条）

来源：`assets/style-template.docx` 首页说明页。此文件是纯文本副本，方便直接读；
若有冲突，以 docx 里的 `word/styles.xml` 为准。

## 样式表（styleId → 名称 → 关键属性）

模版的 styleId 是数字，规则里请写**样式名**（脚本会解析）。

| styleId | 名称 | 关键属性 |
|---|---|---|
| 1 | Normal | 宋体/Times New Roman 12pt；段前段后 120(6pt)；line 288 auto(1.2 倍)；`ind firstLine=480`；`jc=both`；widowControl 关 |
| 2 | heading 1 | 黑体 16pt 粗；段前段后 210(10.5pt)；line 288；`ind firstLine=480`；`jc=left`；keepNext/keepLines；outlineLvl 0 |
| 3 | heading 2 | 黑体 12pt；段前段后 120(6pt)；line 288；`ind firstLine=480`；keepNext/keepLines；outlineLvl 1（无 jc → 继承两端对齐） |
| 4 | caption | 黑体 10pt；无 jc、无 ind → **继承 Normal 的两端对齐与 480 缩进，段落必须补居中 + firstLine 0** |
| 5 | Title | 宋体 19pt 粗；段后 120；line 288；`ind firstLine=0`；`jc=center`；keepNext |
| 6 | Normal Table | 默认表格样式；tblCellMar 上下 0 / 左右 108 |
| 7 | Table Grid | 四边 + insideH/V 单线 sz4；9pt 由脚本写到 run |
| 8 | Default Paragraph Font | 字符默认 |
| 9 | 参考文献 | 10.5pt；单倍行距 line 240；`ind left=0 hanging=643 hangingChars=200`；`jc=left`；keepNext/keepLines |
| 10 | EndNote Bibliography Title | 居中，带边框（遗留，未用） |
| 11 | EndNote Bibliography | 两端对齐，带边框（遗留，未用） |
| 12 | Bibliography | 制表位 384，行距 240（遗留，未用） |

页面：A4 `pgSz 11906×16838`；`pgMar top/bottom 1304`、`left/right 1417`、`header/footer 680`；版心 **9072 twips = 16.0 cm**。

## 十三条

1. **样式集是唯一格式来源**。重排他人文档时整段替换对方 `styles.xml`，不保留对方任何样式定义，
   也不要在正文里临时调字号字体。
2. **正文与标题只用样式，不写直接格式**。run 不得带 `rFonts`、`sz`、`szCs`、`color`、`i`、`kern`；
   唯一允许保留 `vertAlign`（上下标）。加粗靠样式，不靠手工 `<w:b/>`。
3. **一级标题 = heading 1**：黑体 16pt 粗、1.2 倍行距、段前段后 10.5pt、首行缩进 480、左对齐、keepNext。
   章标题、摘要标题、参考文献标题都用这一级。
4. **二级标题 = heading 2**：黑体 12pt、1.2 倍行距、段前段后 6pt、首行缩进 480，
   **缩进必须与一级标题完全相同**，不要出现"某一条单独缩进"。
5. **缩进一律用绝对值 firstLine，禁止 firstLineChars**。统一 `w:ind w:firstLine="480"`；
   写成字符会让 Word 按本段字号折算（16pt 标题 → 640），且各软件解释不一。
6. **正文 = Normal**：宋体/TNR 12pt、1.2 倍行距、段前段后 6pt、首行缩进 480、两端对齐。
7. **图注、表题 = caption**：10pt 黑体；因为 caption 继承 Normal 的缩进与对齐，
   **每个图注/表题段落必须显式加"居中 + 首行缩进 0"**。
8. **参考文献条目 = "参考文献"样式**：10.5pt、单倍行距、悬挂缩进 2 字符、左对齐、段前段后 6pt；
   序号半角方括号 `[1][2]`，条目之间不空行。
9. **表格 = Table Grid**：单元格 9pt、表头行加粗、单元格内左对齐（不要两端对齐，窄列会被拉开）、
   单元格边距上下 0 / 左右 108；表宽不超过版心 9072，超宽重新分配列宽。
10. **页面 = A4 纵向，上下 2.30 cm、左右 2.50 cm**；版心 9072 twips。
    插图和表格按这个宽度放，改成更宽的页边距会让图表溢出。
11. **分页行为是样式自带的**：标题 keepNext、图表题 keepNext、参考文献整体 keepNext，
    所以页底大片空白、参考文献挪到新页都正常，不要为此删段或加空行。
12. **保存前清理三样**：① 纯空段落；② `word/stylesWithEffects.xml` 及其在 `document.xml.rels`
    与 `[Content_Types].xml` 的引用；③ 正文里残留的手工字体字号颜色。
13. **交付前自检**：样式集与模版逐字节一致（只允许新增 Table Grid）、无非法 pStyle、
    正文无残留 `rFonts/sz/color`、图表数量与原文一致、所有 XML 可解析、
    LibreOffice 渲染无缺字体且无表格跨页断行（跑 `scripts/retypeset.py verify` + 渲染）。
