# 踩坑总表（按症状查）

## 检索与下载

| 症状 | 根因 | 正确做法 |
|---|---|---|
| `academic__search_papers` 反复返回空 | 该接口对多数学科不灵，历史 6 种参数组合全失败 | 改 Europe PMC REST 自写脚本；中文走 playwright 巡站 |
| curl 下到的「PDF」打不开 | PMC 有 PoW 人机验证页 | playwright + `expect_download`；落地后校验 `%PDF-` |
| 出版社站点 403 / Cloudflare 挑战 | 反爬 | 放弃该源，改 OA 全文（Springer/OpenAlex best_oa/archive.org） |
| `web_read` 返回 `Request not allowed` | 该域名拒爬 | 换 `academic__get_paper_details` / `reference__search_by_doi` / playwright |
| 下载中断 | 网络 | 同一条 curl 加 `-C -` 续传，别换命令 |
| 中文文献凑不够一半 | 只用了英文库 | 台港刊物（史语所集刊、故宫学术季刊）+ 国家哲社文献中心 |

## Zotero

| 症状 | 根因 | 正确做法 |
|---|---|---|
| `create_collection` 报参数错 | 参数名是 `name` 不是 `collection_name` | 改 `name` |
| `add_attachment` 报错 | 参数名与 `create_item` 不一致 | 用 `item_key` + `file_path` + `title` |
| 引注全变占位符 `{{SECRET_xxx}}` | 输入混入占位符 | `--dry-run` 先查，正则 `^[A-Z0-9]{8}$` 校验 |
| Word 里编号不更新 | 域没刷新 / WPS 不支持 | Word 里 Ctrl+A→F9；WPS 用 `--static` |
| 部分文献「找不到」 | `fetch_items()` 硬编码 `limit=100` | 分批，或精简到 100 条内 |
| 文献表编号全是 0 | `item_ids()` 读了非活动库 `~/Zotero/zotero.sqlite` | 确认 Zotero 用 `-datadir "<ZOTERO_DATADIR>"` 启动；查 `"id":0` |
| 作者名颠倒 | `split_name` 假定 Given Family | 逐条对照原文题名页，`update_item` 只改 creators |
| 中文作者被拆成两段 | 没按中文规则 | `firstName:""`，全名进 `lastName` |
| 浏览器访问 23119 被拒 | Zotero 故意拦浏览器 | 用 `curl.exe` |
| `.csl` 不生效 | 没放对位置 | 放 `%USERPROFILE%\Zotero\styles\` 并重启 Zotero |

## Word 构建

| 症状 | 根因 | 正确做法 |
|---|---|---|
| `retypeset verify` FAIL：直接格式 | 某处 `run.bold=True` 或手写字体 | 删掉，改用样式 / `BoldLabel` |
| 摘要标签没加粗 | zcite 丢了自定义字符样式 | postprocess 的 `ensure_label_style` 补回 |
| 参考文献没悬挂缩进 | Zotero 写了 `w:ind`/`w:jc` | 后处理剥直接格式再套命名样式 |
| 参考文献出现英文行 / 带 URL、DOI / 姓名全大写 | 样式用错或手打了文献表 | 改用默认样式 `GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）`（`--style gbt7714-2015-bilingual`），文献表只由 `zcite_docx.py` 生成 |
| 行内引注只有裸数字、没有方括号 | CSS/样式用了无 `prefix="[" suffix="]"` 的变体 | 默认样式的 citation 自带 `[ ]` 与 `vertical-align="sup"`，缓存文本应为 `[3]`、`[9,10]` |
| Zotero 刷新时重排成别的样式 | docx 缺 `ZOTERO_PREF_n` 文档变量 | 让 zcite 写域（会同时写 `w:docVars`）；手搓 docx 时须自行写入 styleID |
| 参考文献后多一页空白 | 标题段设了 `page_break_before` | 改 false |
| 图注不居中 | Caption 样式无 alignment | 段级显式居中 + `firstLine=0` |
| 图片太大出界 | 宽度没按版心换算 | ≤16 cm，常用 12–14 cm |
| docx 打不开/损坏 | 保存前塞了非法 XML | 用 python-docx 正常保存，别手拼 zip |
| `tempfile.mkdtemp()` 不可写 | 沙箱临时目录限制 | 改到项目内 `build/tmpzcite` |
| 中文路径报 500 | 编码 | 用相对路径或先 cd 到目录 |
| PDF 里字变方块 | 目标机缺字体 | 全部宋体/TNR，不用特殊字体 |
| 字数怎么调都不对 | 在句子上纠缠 | 优先砍内容不砍句式；必要时砍掉一个大标题 |

## PPT

| 症状 | 根因 | 正确做法 |
|---|---|---|
| 所有文字变白方块 | 纯文字组自带 `#FFFFFF` freeform 覆盖层 | `strip_covers` 删掉这些块（实测 74 块） |
| lint 假报 COVERED | `path_bbox` 没处理 `A` 弧指令 | 改成贝塞尔近似（k=5.3019），别改回去 |
| 中文字体没生效 | 写了「黑体/宋体」中文名 | 写英文族名（`SimHei` / `SimSun` / `Times New Roman`） |
| 字溢出框 | 自研估宽按 1.0em 偏乐观 | 按 1.12em/汉字，24 px → 26.88 px/字 |
| `quality_gate=failed` | 报告比源文件旧 | 重跑 `refresh-summary` → `quality_checker` |
| 单页预览黑屏 | roundtrip 三重所有权校验 | 改「静态 lint + 整册重建」 |
| 导出被拦 | 模板 `.wdp` 滤镜层 | 派生 clean 源（剥滤镜）后导出 |
| 目录页序号塌行 | 导出器缺陷 | 自绘 chip，不用自动编号 |
| 复用页链式污染 | `_originals/` 缺失 + 命名冲突 | 复用页命名 `slide_NN` → `pNN` |
| 批量替换后文件半损坏 | save 前崩溃 | 改完先写临时文件再原子替换 |
| 导出 PNG 0 张 | WPS COM `OutDir` 没以反斜杠结尾 | `-OutDir "<输出目录>"`，且 `Open($p,$true,$false,$true)` 第四参 true |
| Chrome 截图全白 | `--screenshot` 传了 SVG 字符串 | 传 `file:///<绝对路径>.svg` |
| 缩略图有伪影 | 截了低分辨率 | 用 `fitz.Matrix(2.4,2.4)` → 2304×1296 |
| 删副标题后残留蓝线 | 展平残留 | 整组删底部 7 条继承窄条 |
| 正文里出现 `Uni` 残字 | 字体替换残留 | 全量搜 `Uni` 并替换 |
| 出现 `&amp;quot;` | XML 实体双重转义 | 写入时只转义一次 |
| 图片预算报错 | route 级图片预算（不是 PPT 工具） | 拼 3×3 图 / 拆子智能体 / 压图 / 换会话 |
| pptx 用 WPS 打开字体变样 | WPS 字体映射 | 交付说明里注明「建议 PowerPoint 打开」 |

## 语言与内容

| 症状 | 根因 | 正确做法 |
|---|---|---|
| 用户说「AI 味重」 | 否定-对照、总分结构、填充短语 | 跑 `lint_language.py` + `clean-user-facing-text` |
| 用户说「别防御性写作」 | 免责、自谦、证据撒娇 | 按 writing.md §3 的表逐类删 |
| 满屏「先说一个 / 一句话 / 先分清两层」式金句 | AI 金句壳（writing.md §3.6） | 拆壳直述：删开场白与对仗，落成有证据的陈述句；开场白跑 `lint_language.py` 抓 |
| 用户说「删太多，回退」 | 把论证支柱也删了 | 恢复到上一版，只删真正的防御句 |
| 标题被嫌「像话题不像论点」 | 名词短语 | 改成论断句 |
| 大纲做成教学大纲 | 理解错「大纲指导」 | 立刻重写，旧稿进 `99_归档` |
| 引用一处多篇变成 `[2][3]` | 写成了 `[@A][@B]` | 写成 `[@A; @B]` |

## 流程与协作

| 症状 | 根因 | 正确做法 |
|---|---|---|
| 工具列表里没有 `zotero__` / `reference__` / `academic__` / `searchlight__` / `playwright__` 前缀 | 这几个 MCP 没装或没注册 | 照 `references/mcp-setup.md` 装 → 注册 → 验证；装不上按该页 §5 如实报降级 |
| 装了 zotero MCP 但一启动就崩：`No module named 'mcp.server.fastmcp'` | 装了 `mcp-zotero` 0.3.0，与 mcp 2.x 不兼容 | 改装 PyPI `pyzotero`（入口 `pyzotero-mcp`），删掉 `mcp-zotero` |
| MCP `Missing required argument … input_value={}` | 参数没嵌进 `arguments` | `{"name":"srv__tool","arguments":{...}}` |
| MCP 超时 | 工具硬顶 50 s | 缩小查询、先列表再逐条取 |
| 并行子代理互相覆盖同一个 md | 同时写 | 审查代理只读；用 SHA-256 比对 |
| 修改被拒（沙箱） | workspace-write 限制 | 申请最窄的更大权限，别换 shell 绕过 |
| 用户说「别问了直接做」 | 问太多轮 | 转 `--fast` 或 `--no-ask`，事后补确认单 |
