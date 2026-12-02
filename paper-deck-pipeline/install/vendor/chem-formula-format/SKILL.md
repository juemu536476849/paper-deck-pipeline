---
name: "chem-formula-format"
description: "Fix chemical formula typography in Word .docx: subscripts for stoichiometry (CO2 -> CO₂) and superscripts for ionic charge (NO3- -> NO₃⁻). Use when the user says 化学式下标, 化学式上下标, 化学式排版, 检查化学式格式, 离子电荷上标, chemical formula subscript, formula formatting in Word, or asks to make a manuscript's formulas publication-ready."
---

## Output Language Constraint

All human-readable generated artifacts must be written in Simplified Chinese. Keep code, commands, file paths, element symbols, and chemical formulas unchanged.

# 化学式上下标排版

把 Word 稿里的化学式改成论文规范：元素计量数下标、离子电荷上标、结晶水系数正体。
直接改 Word 的字符格式（`w:vertAlign`），不是塞 Unicode 小字符，所以转 PDF、复制粘贴、
改字号都不会错位。

## 何时使用

- 用户说「化学式要标下标」「CO2 的 2 是下标」「NO3- 的 - 是上标」
- 投稿前统一整篇 Word 稿的化学式排版
- 从别处粘来的稿件里 `CO2`、`Fe3+`、`SO42-` 全是大字平排

## 用法

```bash
# 1) 先看一眼会改什么（不写文件）
python scripts/chemformat.py manuscript.docx --check

# 2) 确认后生成新文件
python scripts/chemformat.py manuscript.docx -o manuscript_chem.docx

# 3) 单句快速校验
python scripts/chemformat.py --text "CO2, NO3-, Fe3+, SO42-"
```

**永远先跑 `--check`**：脚本会逐条打印 `原文 -> 改后`，人工扫一遍再落盘。
改动只发生在化学式所在的 run 上，其余文字、样式、图表一律不动。

## 判定规则

| 输入形态 | 处理 | 示例 |
|---|---|---|
| 元素符号后的数字 | 下标 | `CO2` → CO₂，`Al2O3` → Al₂O₃ |
| 括号后的数字 | 下标 | `Ca(OH)2` → Ca(OH)₂ |
| 小数计量数 | 下标 | `Ru0.3Ti0.7O2` → Ru₀.₃Ti₀.₇O₂ |
| 单原子离子：数字+符号 | **整个**数字和符号作上标 | `Fe3+` → Fe³⁺，`Cl-` → Cl⁻ |
| 多原子离子：末尾 2 位数字 | 末位拆成电荷，前位留下标 | `SO42-` → SO₄²⁻，`Cr2O72-` → Cr₂O₇²⁻ |
| 多原子离子：符号无数字 | 符号单独上标 | `NH4+` → NH₄⁺，`NO3-` → NO₃⁻ |
| 结晶水 `·n` | `·` 和系数保持正体 | `CuSO4·5H2O` → CuSO₄·5H₂O |
| 已有 Unicode 上下标 | 转成真上下标 | `CO₂`、`NO₃⁻` → 真下标/上标 |
| 希腊/轨道标注 | 不处理，保持原样 | `d(z2)`、`2p` |

### 核心歧义：`Fe3+` 和 `NO3-` 长得一样，规则不同

- `Fe3+` 是**单原子**离子 → 3 是电荷，读作 Fe³⁺
- `NO3-` 是**多原子**离子 → 3 是氧的计量数，`-` 才是电荷，读作 NO₃⁻
- 脚本按「元素种类数」判断：只有一个元素 → 数字归电荷；多个元素 → 数字归下标

第二条兜底规则：多原子离子末尾出现两位以上数字（`SO42-`、`Fe(CN)63-`），
默认末位是电荷、前面留下标。这条对碳酸盐/硫酸盐/氰合物都对，但遇到
`C60+`（富勒烯）这类会判错——所以电荷数被限制在 9 以内，
`C60+` 仍输出 C₆₀⁺，不会变成 C⁶⁰⁺。

**已知需要人工复核的情形**（`--check` 时重点看）：

- 单原子 + 大数字：`O2-`（超氧）输出 O²⁻ 是对的，但 `H2+` 这类罕见写法会被吞成电荷
- 配平系数紧贴分子式：`2H2 + O2` 里`2H2`只能靠前面的数字不含元素符号来区分，正常
- 有机缩写、聚合物 `(C2H4)n` 的 `n` 不处理
- 反应箭头、等号、条件符号不处理

## 验证

```bash
# 回读 docx，把 vertAlign 还原成 <sub>/<sup> 看结果
python scripts/dump_docx_markup.py manuscript_chem.docx
```

交付前必做：`--check` 的输出里不能有「化学式被拆错」的行；`dump_docx_markup.py`
的输出要和正文一致，且非化学内容（`pH 7`、`10 wt%`、`Fig. 3a`、`#12`）保持原样。

## 实现要点

- 逐个 run 解析并原地拆分成多个 run，`w:rPr` 深拷贝 → 加粗、斜体、字号、字体全部继承
- `vertAlign` 按 OOXML schema 顺序插入（放在 `w:lang`/`w:rtl` 之前），避免 Word 报"内容有问题"
- 跳过含 `w:drawing`（图片图表）和 `w:fldChar`（域代码）的 run
- 覆盖正文、表格、页眉页脚
- 上标负号用 U+2212（真减号），比 hyphen 更符合排版规范

## 已知限制

- 一个化学式被 Word 拆到多个 run 里（例如中途改过字体）时，单个 run 内可能只处理到一半；
  遇到这种先统一字体再跑
- 文本框（textbox）、公式编辑器（OMML）、SmartArt 内不处理
- 不做化学正确性校验：只认「数字该是下标还是上标」，不判断分子式本身对不对

## 来源

- 规则与 `vertAlign` 拆 run 思路参考 [s-choung/Research-Skills · docx-scientific-formatting](https://github.com/s-choung/Research-Skills/tree/master/skills/docx-scientific-formatting)
  （原技能是韩文说明文档，无脚本；本技能重写为可执行的 Python 实现并补充了电荷歧义规则）
- 化学式撰写惯例：IUPAC《Quantities, Units and Symbols in Physical Chemistry》
- 同类工具参考：[ChemFormatter](https://christopherking.name/ChemFormat/)、[ChemSpaces Chemical Formatter](https://chemspaces.com/tools/FormulaFormatter.html)
