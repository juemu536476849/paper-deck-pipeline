# Zotero：从 0 到能配合本流水线干活

本流水线把 Zotero 当**引注引擎 + 文献库**，不是可选工具：
S1–S2 的文献要落进 Zotero 库，S5 的 Word 引注域和参考文献表由 Zotero 用**同一个 CSL 样式**渲染。
没有 Zotero = 没有引注 = 只能手打参考文献（手打的编号和格式必然对不上）。

---

## 1. 装 Zotero 本体

| 项 | 值 |
|---|---|
| 官网 | <https://www.zotero.org/download/> |
| 版本要求 | **Zotero 7 或更高**（7.0 是 2026 年内的主力版本） |
| 平台 | Windows / macOS / Linux 都有官方安装包 |

装完首次启动，Zotero 会自建**数据目录**（存 `zotero.sqlite`、`storage/`、`styles/`）：

| 平台 | 默认数据目录 |
|---|---|
| Windows | `%USERPROFILE%\Zotero` |
| macOS | `~/Zotero` |
| Linux | `~/Zotero` |

### 1.1 自定义数据目录（可选，多库用户建议做）

```text
Windows：右键 Zotero 快捷方式 → 属性 → 「目标」末尾追加
         zotero.exe -datadir "<新数据目录>"

macOS/Linux：命令行启动
         zotero -datadir "$HOME/ZoteroData"
         （Linux 桌面图标还要改 ~/.local/share/applications/zotero.desktop 的 Exec 行）
```

**装完一定要把环境变量指过去**，本 skill 的脚本和 `install.py` 都读它：

```bash
export ZOTERO_DATADIR="$HOME/Zotero"        # macOS/Linux
setx ZOTERO_DATADIR "%USERPROFILE%\Zotero"  # Windows（重开终端生效）
```

判断 Zotero 到底在用哪个数据目录：**编辑 → 首选项 → 高级 → 文件和文件夹 → 数据目录位置**。

---

## 2. 装插件

### 2.1 两种装法

**A. 插件市场（新手推荐，一次搞定）**

1. 先手动装「Zotero 插件市场 Add-on Market」（第一次只能手动，见下表备注）
2. Zotero 窗口：**工具 → 插件市场**
3. 搜插件名 → 点安装 → 重启 Zotero

**B. 手动装 .xpi**

1. 从插件仓库 Releases 下载 `.xpi`
2. Zotero 窗口：**工具 → 插件 → 右上角齿轮 → 从文件安装插件…** → 选 `.xpi`
3. 重启 Zotero

### 2.2 插件清单

#### 必备（流水线直接依赖）

| 插件 | 干什么 | 仓库 |
|---|---|---|
| **Ethereal Style**（样式管理器） | 在 Zotero 里可视化列出/编辑 CSL 样式，改样式从此不用手改 XML；确认"我用的到底是哪个 GB/T"就靠它 | <https://github.com/muisedestiny/zotero-style> |
| **Translate for Zotero** | PDF 全文/划词/批注翻译，S2 精读时对照原文 | <https://github.com/windingwind/zotero-pdf-translate> |
| **Zotero 插件市场**（Add-on Market） | 一键装插件，后面几个都靠它 | <https://github.com/syt2/zotero-addons> |

#### 强烈建议

| 插件 | 干什么 | 仓库 |
|---|---|---|
| Jasminum 茉莉花 | 中文文献元数据抓取 + 中文翻译器 | <https://github.com/l0o0/jasminum> |
| Ethereal Reference | 从 PDF 里识别并抓取引文，一键入库 | <https://github.com/MuiseDestiny/zotero-reference> |
| BiRead | 双语对照阅读，边读边对照 | <https://github.com/WWeiyiWang/BiRead> |
| Sci-Hub Plugin for Zotero | 按 DOI 自动补 PDF（合规性自负） | <https://github.com/ethanwillis/zotero-scihub> |
| llm-for-zotero | AI 精读整库论文，自带 MCP | <https://github.com/yilewang/llm-for-zotero> |

#### 不需要装

**Linter / ZotFile / ShortDOI（DOI Manager）/ Green Frog（updateifs）/ KeepZotero 也不需要。**
它们解决的是元数据规范化、附件重命名、DOI 短化、影响因子显示、后台常驻，与本流水线（导入 → 域引注 → 参考文献排版）无关；2026-12 起从清单移除，已装的可直接卸载。

**Better BibTeX 不需要。** 本流水线的 `[@KEY]` 用的是 Zotero 条目的 **8 位内部 key**（`zotero-word-cite` 直接从 Zotero 本地 API 取 `key` 字段），
不是 BBT 的 citekey。想要人类可读的 citekey（如 `wang2024slm`）再自行装 BBT，两者不冲突。

---

## 3. 引注样式：全流程最关键的一步

### 3.1 为什么样式必须唯一

正文的上标编号和文末的参考文献表都由 Zotero 用**同一个 CSL** 渲染。
样式不一致或选错 → 正文是 `[1][2]`、文末顺序却是乱的；或者文末冒出 DOI，而学校要求不写 DOI。
**流水线默认样式（用户不指定时就用它）：**

> `GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）`

### 3.2 随包安装（推荐，一步到位）

`install.py` 的第 3 步已经把 CSL 复制到：

```text
<ZOTERO_DATADIR>/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl
```

装完 **重启 Zotero** → **编辑 → 首选项 → 引用 → 样式** → 下拉里选
「GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）」。

> **看不到这个样式？** 说明 Zotero 用的不是这个数据目录。
> 查真实路径：编辑 → 首选项 → 高级 → 文件和文件夹 → 数据目录位置；
> 然后把 `ZOTERO_DATADIR` 指向它，重装一次 CSL，或直接把 `.csl` 文件丢进那个目录下的 `styles/`。

也可以手动复现这一步：

```bash
cp paper-deck-pipeline/assets/styles/gbt7714-2015-bilingual-nouppercase-nourldoi.csl \
   "$ZOTERO_DATADIR/styles/"
```

### 3.3 从社区下载（想自己挑版本时）

<https://zotero-chinese.com/styles/> 搜「7714」，找到同名样式下载 `.csl`，
丢进 `<ZOTERO_DATADIR>/styles/` 或在 Ethereal Style 里导入。

### 3.4 核验这就是你要的那个样式

打开 `.csl` 文件（或 Ethereal Style 里看属性），逐条对：

| 检查项 | 期望值 |
|---|---|
| `<title>` | `GB/T 7714—2015（顺序编码，双语，姓名不大写，无URL、DOI）` |
| `et-al-min` | `4`（4 位作者后用「等」） |
| `names-uppercase` | **不存在**（姓名不大写） |
| DOI / URL | 只出现在 `access-url` 宏内，且该宏只被「网站/网页/预印本」分支调用 → **期刊论文不输出 DOI/URL** |
| 行内样式 | 上标方括号 `[1]`、`[9,10]`，`collapse="citation-number"` |
| 文末条目 | 每条**单行**（不追加英文行）、题名后接 `[J]`/`[M]`、刊名，年，卷（期）：页码 |

这四条（et-al-min=4 / 无 names-uppercase / 无 DOI-URL / 单行）正是它**不等于官方 GB/T** 的地方，改样式时别把它们改回去。

### 3.5 在 Ethereal Style 里改样式

Ethereal Style 提供（Zotero 内）样式列表、最后更新日期、在线编辑、另存副本、恢复默认。

**改样式的规矩**：不要覆盖同名样式，改完**另存为新名字**再在引用里切过去。
同名样式会被 Zotero 升级或样式同步冲掉，改动全丢。恢复默认同理。

### 3.6 样式相关的常见坑

| 症状 | 原因 | 处理 |
|---|---|---|
| Word 里正文编号正常，文末参考文献顺序乱 | 域没刷新 | Word 里全选按 `F9`；或 Zotero 点「刷新」全部 |
| 引注域变成普通文字 | 文档被拆过域/另存过 | 重新生成引注，定稿后别再手改引注 |
| 文末突然冒出 DOI | 样式被换成了官方 GB/T，或被更新覆盖 | 确认选的是带「无URL、DOI」的样式，重新刷新 |
| 改了样式完全没反应 | Zotero 缓存 + 改的不是当前样式 | 重启 Zotero；确认改的就是引用面板里当前选中的那个 |
| 样式下拉里根本没有这个样式 | CSL 没放进当前数据目录的 `styles/` | 按 3.2 排查数据目录 |

---

## 4. 让 Zotero 和 agent 连通

本 skill 走 Zotero 的**本地 HTTP API**（固定端口 `23119`）。Zotero 必须处于**运行状态**。

```bash
# 应返回 JSON
curl -s -H "Zotero-API-Version: 3" "http://127.0.0.1:23119/api/users/0/items/top?limit=1"
```

> **不要用浏览器打开 `127.0.0.1:23119`。** Zotero 的本地 API 会主动拒绝浏览器请求（防止恶意网页读你的文献库），
> 返回 `Request not allowed`。检查一律用 `curl` 或 MCP 客户端。

MCP 侧的 `zotero` 服务器配置见 [`MCP.md`](MCP.md)。

---

## 5. 自检

```bash
python install/check_deps.py
```

会检查：本地 API 可达、数据目录存在、`styles/` 里有 `.csl`、Node.js 在不在（`zcite_docx.py` 需要）。
Zotero 没启动时它会明确告诉你「启动 Zotero 再跑一次」。

---

## 6. 术语对照

| 词 | 含义 |
|---|---|
| **条目 key** | Zotero 内部 8 位 key（形如 `ABCD1234`）。本流水线的 `[@KEY]` 就是它，写进 Markdown 后由 `zcite_docx.py` 替换成 Word 引注域 |
| **collection key** | 分类 key。S1 导入文献时的目标分类 |
| **CSL** | Citation Style Language，Zotero 的引注样式文件格式（`.csl`） |
| **引注域** | Word 里的 Zotero field（`ADDIN ZOTERO_ITEM CSL_CITATION ...`）。换样式后刷新即可全局重排 |
| **母版（Word 模板）** | 论文排版用的 `.docx` 模板，跟 Zotero 无关，见 [`INSTALL.md`](INSTALL.md) 第 5 步 |
