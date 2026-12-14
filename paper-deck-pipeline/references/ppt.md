# S7 PPT：按模板出可编辑汇报

## 0. 入口与真身

| 来源 | 解析方式 |
|---|---|
| `install/vendor/ppt-master-skill` | 随包安装器装上的副本（默认路径，`$PAPER_SKILL_ROOT` 第一候选） |
| 用户自己的 skills 目录 | `$PAPER_SKILL_ROOT` 里显式给出的路径 |
| 上游仓库 | `ppt-master` 是独立项目（MIT），需按 `docs/SKILLS.md` 单独安装；本包不内嵌它 |

**路径不要写死**：先 `python install/check_deps.py` 探测，它会打印每个子 skill 的实际位置；
确实没装再按 `docs/SKILLS.md` 装。

`ppt-master-skill` 的 frontmatter `name` 实际写的是 `ppt-master`；**不能用 `skill` 工具加载**，只能读文件（见 SKILL.md §6.1）。

**Windows 用 `python`，不是 `python3`**——部分 Windows 环境没有 `python3` 命令，照抄上游 SKILL.md 里的 `python3` 会直接失败。

## 1. 强制加载顺序（不许跳）

```
读 SKILL.md
→ python3 "${SKILL_DIR}/scripts/attribution_guard.py"    # 非 0 立即停止，不得绕过
→ 读 workflows/routing.md
→ 选唯一一条顶层路由
→ 只读该路由的 runtime authority
```

本项目一律走 **Edit Native PPTX** 路由（`workflows/edit-native-pptx.md`）。
它的章节：When to Run(L22) / Inputs(L28) / Import(L36) / Plan(L56，含 4.1 page plan L60、4.3 Confirmation L97 **BLOCKING**) /
Edit Pages(L103) / Notes(L133) / Export(L145) / Boundary(L173)。

`SKILL_DIR` 必须是 host 给的绝对目录，禁 `cd`、禁猜路径。

## 2. 最小闭环（照抄）

```
① 路由判定 → Edit Native PPTX
② pptx_to_svg.py 模板.pptx -o <ws> --inheritance-mode both --roundtrip
     → authoring-svg-flat/slide_01..18.svg（1280×720；1px=0.75pt=9525EMU）
     → sources/source.pptx、validation/conversion-report.json
③ page_plan.json（骨架复用，一页可多次复用，命名 pNN）+ 用户确认【BLOCKING】
④ 字体英文族名归一 + 行距用 tspan dy=1.5×字号（配色默认不动，除非用户要求改色）
⑤ 逐页改 SVG，每轮 svg_lint.py 迭代到清零
⑥ svg_authoring_view.py --refresh-summary
⑦ svg_quality_checker.py
⑧ svg_to_pptx.py --roundtrip
⑨ verify：导出 PNG → audit_pdf.py → contact_sheet 拼图 → 子智能体看图
⑩ finalize：覆盖交付件 + delivery_check + 重算字节与 SHA256 → README + 交付说明 + 瘦身
```

## 3. 四个不可省的卡点

1. **字体必须写英文族名**。`EA_FONTS` 白名单只认英文名，写「黑体/宋体」会静默回落 SimSun。
   `PPT模板.pptx` 的主题字体实测是 `majorLatin=等线 Light / minorLatin=等线`（日文兜底 `游ゴシック`），
   所以**每一处文字都要显式写族名**，别指望继承主题：标题页 `SimHei`、正文 `SimSun` + `Times New Roman`。
2. **顺序不能变**：`refresh-summary → quality_checker → svg_to_pptx`。
   postflight 读 `validation/svg_quality_report.json`，报告比源文件旧就判 `quality_gate=failed`。
3. **page plan 的页面所有权与命名**：复用模板页时把 `slide_NN` 改成 `pNN`，否则链式污染。
4. **交付件字节数 + SHA256 必须重算**。实测交付说明里记的 SHA 和现文件已不一致（被 WPS 重存过）。

## 4. 禁用项（Edit Native PPTX 路由硬规则）

- 不许用 `pptx_template_import.py`
- 不许 `project_manager.py init`
- 不许 `finalize_svg.py`
- 不许建 `svg_output/`
- 唯一导出器：`svg_to_pptx.py --roundtrip`

## 5. 模板解析

两条路，任选：

**A. python-pptx 巡览**（快）：
```python
from pptx import Presentation
p = Presentation("PPT模板.pptx")
for i, s in enumerate(p.slides, 1):
    for sh in s.shapes:
        print(i, sh.shape_id, [round(v/9525,1) for v in (sh.left, sh.top, sh.width, sh.height)], sh.text[:20])
```
输出 `模板对象清单.json`。

**B. 转 SVG**（准）：`pptx_to_svg.py 模板.pptx --inheritance-mode both --roundtrip`，
得 18 张 SVG（模板自带 18 张样例页），1 px = 0.75 pt = 9525 EMU。

**layout 不要靠 PowerPoint 继承**：按骨架挑模板源页，一页可复用多次，名册写 `page_plan.json`。

## 5.5 批量换文：`scripts/deck_fill.py`

手改 6–20 页 SVG 不现实，用本 skill 自带的换文器：

```bash
python "$S/deck_fill.py" --workspace 09_PPT/svg --spec 09_PPT/deck.json
```

`deck.json` 形如：

```json
{
  "pages": [
    {"svg": "p01_cover.svg", "source_slide": 1,
     "texts": {"1": "光反应电子传递的调控节点", "4": "张三", "6": "2026.11"}}
  ],
  "palette": {"#AF5819": "#1F4E79", "#E38239": "#2E75B6"}
}
```

规则：
- `texts` 的键是**页面内第 N 个 `<text>`（从 1 起，文档顺序）**，值是纯文本；`\n` 表示换行。
- 多行会自动写成 `text-model="lines"` 的 `<tspan><tspan>L1</tspan></tspan><tspan data-paragraph-line-break="1">L2</tspan>`，
  行距由生成时写入的 `dy` 控制；**单行槽位塞多行只取第一行并 `[warn]`**。
- 同时写 `page_plan.json`（`{"schema":"ppt-master.roundtrip-page-plan.v1","pages":[{"source_slide":N,"svg":"pNN_xxx.svg"}]}`），
  导出器靠它决定哪页重建。
- `palette` 对全工作区 SVG 做色值字符串重映射。**只在用户明确要求改配色时用**；默认沿用模板自带色系，别自作主张。

**必须先数序号再填**（数错就填到别的框里）：
```bash
python - <<'EOF'
import re; s=open('09_PPT/svg/authoring-svg-flat/slide_09.svg',encoding='utf-8').read()
for i,t in enumerate(re.findall(r'<text[^>]*>(.*?)</text>',s,re.S),1):
    print(i, re.sub(r'<[^>]+>','',t)[:24])
EOF
```
实测：`slide_09/slide_11` 的**页级大标题是第 9 个 `<text>`**（1/3/5/7 是四张卡片标题，2/4/6/8 是卡片正文）；
`slide_02` 目录是 `[3]=01 [5]=02 [7]=03 [9]=04`，`[4]/[6]/[8]/[10]` 才是文案。

### 容量换算（越界会直接把 quality gate 打红）

检查器按 `frame 宽 / (字号 × 1.49)` 估字数。实测 53.33 pt 标题槽只容 **4–7 汉字**，32 pt 目录项 ≈ 8 字，
18.67 pt 卡片正文每行 ≈ 13 字。溢出报错原文：

```
exceeds owning frame <g id="shape-37"> data-pptx-frame on the horizontal axis:
estimated text (101.7, 21.6)-(639.3, 85.6), frame (92.1, 11.5)-(469.2, 85.7), overflow horizontal 45.1%
```

对策：先按估算砍字（标题 4 字最稳），别靠改 frame。

## 6. 视觉规则（用户原话）

- **张数必须由用户确认**（见 `intake.md` Q6）。历史数据里 25 张以上最常见，但 20 张、22 张都出现过，所以给区间建议、不替用户拍板。
- 结构：封面 → **目录页** → 每章**小标题页** → 正文；「目录页 + 小标题页」是用户点名要的，不能省。
- 横线上小标题：**黑体加粗 24–26 号**
- 横线下正文：**宋体 18–22 号，英文 TNR，行距 1.5**（用户写「ntr」，就是 Times New Roman）
- **配色默认沿用模板自带色系**（母版主题色、徽章色、装饰线原色）。**只有用户明确要求改色时才改**——例如历史上有课要求「线条/装饰全冷色、同色系、与单位徽章同色」，那是当次要求，不是通用默认。
- **多图少字**；要放「较多、合适的文献配图」；禁 AI 渲染图、禁卡通图与卡通符号
- **每页不许塞太多小模块**；上下太挤就「全部拉宽」，不要靠压字号硬塞
- **全过程保持版式统一意识**。先确定少量常用模板版式并复用，同类页面统一标题位置、版心、图文比例、字体字号、间距、页码及装饰；允许封面、章节页、图表页按功能作必要变化，不为视觉花样逐页换布局。
- **页内尽量不设小标题**，不堆「小标题 + 一句话」卡片；确需区分独立内容时，只保留最少量标签，并在页计划中说明理由。页级主标题与章节过渡页仍保留，不把它们误删。废止「同页 ≥2 个时才保留」旧规则。
- **优先用简短、连贯的段落替代简单罗列要点**，讲清因果、比较或递进关系；不搬入论文长段，不用缩小字号或挤行距解决容量问题。流程、参数、对照等确需枚举的信息可保留必要列表。
- **PPT 文字必须清除全部防御性写作（六类＋AI 金句句式）**。起草前读 `references/writing.md` §3 与 §3.6，按预先否定、自我辩护、过度保留、推卸论证、重复限定、概念自我防御逐句清理，再过 §3.6 的 14 条金句句式（「先说一个 / 就两点 / 一句话 / 先分清两层 / 别把顺序读反」这类开场白与对仗金句壳一律拆掉）；覆盖标题、正文、图注、表内文字及演讲备注。改成有证据的直接陈述，真实边界条件与不确定性必须保留，不得夸大证据。
- 每页文献写成一行完整信息：`题名. 期刊, 年. DOI`
- 参考文献页、致谢页、封面逐项要素、标题字数上限：**用户没提过，不要编**；要就按学科惯例做并在交付说明里注明「自定」
- 交付件是**可编辑 .pptx**；**PDF 不是用户要求**，要了才做
- 改稿另存新文件保留原格式，**不许破坏性删除**模板/文献/源文件
- **任何情况都不许执行关机命令**（用户改口三次，最终态是「不要关机！！！」）

### 字号与尺寸（px ↔ pt）

| px | pt | 用途 |
|---|---|---|
| 53.33 | 40 | 大标题 |
| 34.67 | 26 | 小标题上限 |
| 32 | 24 | 小标题下限 |
| 26.67 | 20 | 正文 |
| 24 | 18 | 正文下限 |
| 21.33 | 16 | 注释 |

### 每页字数上限（别溢出）

- 标题框 `[92.08 11.51 377.16 74.2]`，原宽只容 ~7 汉字；9–10 字须放宽到 ~520 并同步 `data-pptx-bounds`
- 正文 20 pt：2–3 行
- 卡片 18 pt：标题 + 2 行
- 行宽 = 框右 − x − 8 再 ×0.97，**按 1.12em/汉字估**（24 px → 26.88 px/字）

行距没有 `a:lnSpc`，靠 `<tspan dy="1.5×字号">` 实现。

## 7. 质检

**内容与全套一致性是独立门槛，不能用 SVG lint 通过替代**：

1. 页计划阶段先写全套版式约定，并为每页指定复用版式；如保留页内小标题或列表，记录其必要性。
2. 文案阶段逐句清理六类防御性写作与 §3.6 的 AI 金句句式，以短段落组织解释性内容，避免碎片化要点堆叠。
3. 导出后提取最终 PPTX 的标题、正文、图注、表内文字及演讲备注，按页号留存复核记录；对照源文案再次查六类＋AI 金句句式，防止模板残留与改稿回流。`lint_language.py` 可辅助检查抽取的文本（AI 金句开场白等规则对 PPT 文字同样生效），但其论文专用规则不能直接代替 PPT 判读，正则零命中也不代表六类与金句壳已清空。
4. 全套缩略图横向检查版式一致性，再逐页查页内小标题是否可删、段落是否连贯、是否存在无必要列表。把结果记入交付说明，发现问题先改再导出复检。


**`svg_quality_checker.py` 必须带 `--json`**（2026-11 实测踩坑）：

```bash
python "$P/svg_quality_checker.py" 09_PPT/svg --json
```

不带 `--json` 时 `validation/svg_quality_report.json` **不会刷新**，`svg_to_pptx.py` 读到旧报告 →
`[POSTFLIGHT] quality_gate=failed`，而页面其实没问题。顺序永远是
`refresh-summary → quality_checker --json → svg_to_pptx`。

**`svg_lint.py`** 六类：OVERLAP / CROSS / FLUSH（<5 px）/ UNBALANCED / COVERED（z 序压字）/ OUTSIDE（60..1220 × 0..720）/ TIGHT（<1.35×字号）。
字宽用 PIL `ImageFont(simhei.ttf / simsun.ttc / times.ttf).getlength` 量。
`path_bbox` 必须 arc-aware（`A` 指令只取端点，否则假报 COVERED）。

**`audit_pdf.py`** 四判据：text-overlap / text-crosses-fill / text-on-dark / off-margin；
最终判据 `abs(text_lum - fill_lum) < 70`。

**目检**：`chrome --headless=new --disable-gpu --hide-scrollbars --window-size=1280,720 --screenshot=out.png "file:///<abs.svg>"`
（必须绝对路径，传 SVG 串会静默失败）；或 `libreoffice-kit render --pages "1,2,3"`。

**看图拆分**（省图片预算）：`contact_sheet.py` 拼 3×3 大图；交给子智能体分批看，只回「阻断/建议」两级。

## 8. 图片预算坑

报错原文：

```
pi-ai request images exceed the route image budget; 5 more oldest occurrence(s) must be offloaded.
```

这不是 PPT 工具报错，是 **route 级图片预算**（一次跑到 344 步被 abort）。
解法：①不逐页读 PNG，改读拼图 ②看图拆给子智能体 ③压图（JPEG 冷调重采样、剥 `.wdp` 滤镜层）
④实在不行换新会话接管（旧 jsonl 落盘，新会话读它继续）。

## 9. 图片来源

- 模板自带的校园摄影（冷调）
- Word 报告里已确认的 PNG
- 文献 PDF 原图（`crop_paper_figure.py` 按 bbox 裁，写溯源 json）
- **自绘矢量**（`<g data-pptx-object="shape">`）——matplotlib 出来的 `fig*.png` 实测全部否决（压行/溢出/字小）

## 10. 交付

- `09_PPT/<项目>_汇报.pptx` + `.pdf`
- `交付说明_<项目>.md`：交付件字节+SHA、约束对照表、页结构表、质检明细、如何改、修订记录
- `README-工作区说明.md`：项目说明、目录表、复现命令、注意事项
- 临时目录瘦身（实测 36 MB → 16 MB）
- **导出 PDF 后立刻 `close`**（`component:"wpp"`，`save_changes:false`），否则 WPS 常驻占用
  `svg/exports/~$xxx.pptx`，`rm -rf svg/exports` 报 `Device or resource busy`；先关文档再删目录。
- 交付前必须重算 SHA，并把 `a:ea` 字体统计写进说明（宋体/黑体/TNR 各多少处）

## 11. 兜底

`ppt-master-skill` 不可用时用 `editable-research-ppt`（v1.7.1，JSON 驱动套随包模板 L1–L23 版式、P1–P10 配色，自带 `crop_paper_figure.py`）。
它更轻，但精修能力不如前者，交付说明里要注明走了兜底路线。

## 12. 已知缺陷（round-trip 侧，不是本 skill 的 bug）

**同构文本框塌陷**：`pptx_to_svg.py --roundtrip` 导出时，同一页里「结构完全相同、只有 y 不同」的若干文本框
会被合并到同一个 `a:off`，视觉上表现为「4 个徽章里只有第 1 个有字，其余位置只剩空方块」。

2026-11 实测（`PPT模板.pptx` 目录页 slide_02）：

| 检查对象 | 结果 |
|---|---|
| SVG 源文件 `p02_toc.svg` | 4 个数字的 `y` = 338.48 / 440.63 / 542.78 / 644.93，四个 group 的 `id` 与 `data-pptx-source-ref` 全不同 |
| 导出 pptx `slide2.xml` | 4 个 `0X` 的 `a:off` 全是 `(7609840,2644918)`；4 个「输入标题」全是 `(8634226,2737250)` |
| 未编辑页单页导出（`page_plan` 只有 `{"source_slide":2}`） | 同样塌陷 → **与 deck_fill 的换文无关** |

结论：这是模板页本身「多个同构小文本框」撞上 round-trip 重建的已知限制。对策按优先级：
1. 换一版目录页（不用数字徽章，或用 `- ` 列表）；
2. 把数字改成**不同长度**或加不同后缀（`01`/`002`）让结构不再同构，再导出验证；
3. 导出后交付说明里如实写明该页已知缺陷，不假装通过。

同类风险页：任何「四条并列卡片、编号徽章 + 文案」的模板页。**导出前先用 `page_plan` 单页试导一次**，
用 `python -c` 读 `ppt/slides/slideN.xml` 比对 `a:off`，别等全套做完才发现。
