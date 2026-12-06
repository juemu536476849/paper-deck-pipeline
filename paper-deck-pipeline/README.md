# paper-deck-pipeline

**一句话需求 → 成套学术交付**：文献检索入库 → 课程论文 → 汇报 PPT。

> **主用途是写课程论文。** 选题 → 找文献 → 精读建证 → 写作 → 去 AI 味 → Zotero 动态引注 →
> Word 母版排版 → 出 PDF → 答辩 PPT，一条流水线走完。
> 文献检索和汇报 PPT 是这条链上的两端，不是三个独立产品；按需只做其中一段也支持。

这是**编排层 skill**：不重复实现排版引擎、引注引擎、PPT 引擎，
只决定**何时读哪个子 skill、跑哪个脚本、过哪道门槛**。

写作口径里有一条硬约束：**题名与各级小标题必须简短、学术化、书面语**——题名 ≤15 字（硬上限 20）、
一至三级小标题统一 ≤11 字（硬上限 15），禁口语词、第二人称「你」、问号感叹号、冒号分号与「本文将…」导航句。
判据只有一份 `scripts/heading_rules.py`，大纲（S3）、源稿（S4）、docx（S6）三处都过
`scripts/check_headings.py` 闸门，非 0 不得往下走。

参考文献悬挂缩进同理：口径只有一份 `scripts/ref_indent.py`（左缩进=悬挂=22pt、制表位同位置、
`[n]` 后是制表符），`postprocess_paper.py` 自动修、`verify_docx.py` 常开查，模板与成品都过。

## 第一次用先读

| 文档 | 内容 |
|---|---|
| [`docs/INSTALL.md`](docs/INSTALL.md) | **从 0 开始安装**（主入口，八步） |
| [`docs/ZOTERO.md`](docs/ZOTERO.md) | 装 Zotero + 3 个必备插件 + **引注样式** |
| [`docs/MCP.md`](docs/MCP.md) | 8 个 MCP 的配置与调用铁律 |
| [`docs/SKILLS.md`](docs/SKILLS.md) | 子 skill 分工与安装（含上游 PPT skill） |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | S0–S7、数据流、怎么拆包 |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | 依赖与授权，分发前必读 |

## 三条命令装好

> 想直接交给 AI：把 `docs/AGENT-SETUP.md` §1 那段话发给它——依赖、7 个 MCP、Zotero 插件、skill 都按机器可验的步骤配，最后用 `check_deps.py --json` 验收。

```bash
python install/install.py
pip install -r install/requirements.txt
python install/check_deps.py
```

> **安装器只做三件事**：① 装本 skill 和内嵌子 skill 到你的 skills 目录；
> ② 把引注样式 CSL 放进 Zotero 数据目录；
> ③ 打印剩下的手工步骤。
> **它不会替你装 MCP。** MCP 服务器（zotero / reference / academic / searchlight / playwright 等）
> 要按 [`docs/MCP.md`](docs/MCP.md) 自己配一次；`check_deps.py` 只**检测**你配没配，不会替你写配置。
>
> **但 agent 会兜底**：skill 的铁律 11 规定，agent 读到 skill 就先体检这七个 MCP 在不在位（`wps` 除外），
> **缺的本轮当场装上**（配方在 `references/mcp-setup.md`）；实在装不上会如实说明哪一段降级，
> 而不是假装装好了。

## 目录

```text
SKILL.md                  编排层主文件（铁律 + 门槛 + S0–S7）
references/               各阶段怎么干（14 篇，含 mcp-setup.md）
scripts/                  15 个脚本（零硬编码路径）
assets/
  paper-project.template.json   契约模板
  模版_占位.docx                占位母版（换成你自己的）
  styles/*.csl                  引注样式
install/
  install.py              一键安装器
  check_deps.py           依赖体检（--json 给 agent 读）
  mcp.example.json        7 个必装 MCP 的可抄配置
  requirements.txt
  vendor/                 8 个内嵌子 skill
docs/                     安装与架构文档
  AGENT-SETUP.md          交给 AI 配置的 prompt + 机器可验契约
  MCP.md                  8 个 MCP（除 wps 外 7 个必装）
```

许可：本仓库代码与 4 个原创子 skill 为 Apache-2.0（见 `LICENSE`）。
`install/vendor/` 下另有 4 个子 skill 改编自上游 MIT 项目（`humanize-paper`、`clean-user-facing-text`、
`remove-ai-marks`、`ref-downloader`），沿上游许可，见各自目录的 `LICENSE` 与 `NOTICE.md`，
汇总见 `THIRD_PARTY_NOTICES.md`。
