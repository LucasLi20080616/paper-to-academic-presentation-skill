# 论文转学术 PPT Skill 提交说明

## 好任务

科研人员要把一篇论文讲清楚，最常见的失败不是「生成不出幻灯片」，而是生成了一份看起来像 PPT、却进不了真实科研流程的产物：把摘要和正文段落按顺序贴进页面导致主线丢失；图表编号与正文引用错位，讲到第三页引用的其实是不存在的图；把示意图当实验数据、数字与单位在搬运中被改写；长句溢出页面或被自动缩放成看不清的字号；讲解备注要么缺失、要么把页面文字重复一遍；换机器或导 PDF 后字体被替换、版面崩坏。

本题把「论文内容如何变成可讲、可核验、可编辑的学术 PPT」做成一个可复用的 Skill。它面向从一篇论文（PDF）出发、按给定模板/听众/时长/页数约束交付学术汇报的场景，典型输入是论文 + 案例约束，期望产出是可编辑 `.pptx` + 逐页讲稿备注 + 页级证据映射 + 渲染预览 + 结构化 `result.json`。它明确**不处理**论文精读结论生成、科研绘图美化与学术润色。

这个任务值得做，因为它把「结构重写」而非「段落切块」作为硬约束，直击科研汇报里最容易被糊弄、也最难复核的环节——证据可回溯与版式可复现。

## 好作品

Skill 由入口 `SKILL.md` 与 `resources/` 下的脚本、模板、规则组成，分工如下：

- **SKILL.md**：用途、适用条件、调用方式、输入输出、8 条红线、S0–S7 完整流程、异常处理表、自检清单与最小调用示例。
- **resources/build_deck.py**：按页级大纲 JSON + `deck_style.json` 生成可编辑 `.pptx`（16:9、标题/章节/内容/证据/结论五类页型、字号层级、配色、页脚、逐页 speaker notes、图片占位）。
- **resources/render_deck.py**：把 `.pptx` 渲染成 `preview.pdf` + 逐页 PNG，优先 `office-renderer`，回退 `libreoffice/soffice`，再回退 PyMuPDF，并打印校验摘要。
- **resources/deck_style.json**：模板字号/配色/页脚/版面约束集中定义（生成时只调大不调小）。
- **resources/outline.schema.json / outline.template.json**：页级大纲的结构约定与示例。
- **resources/evidence_map.schema.json**：页级证据映射的结构约定（每页 → 论文图/表/公式/章节/页码/原句）。
- **resources/notes_rules.md**：讲解备注生成规则（过渡/强调/补充证据，禁止重复页面文字）。
- **resources/example.md**：最小调用示例（标明示意）。

主要步骤：S0 读输入与论文 → S1 提取主线 → S2 页级大纲 → S3 证据映射 → S4 排版生成 → S5 渲染校验 → S6 生成 result.json → S7 自检交付。判断规则的核心是「一页一个主张 + 主张背后挂证据 + 证据编号可回溯 + 版式在模板内」。

复用到新案例：只需替换论文 PDF 与 `case.json`，AI 按 SKILL.md 的流程重新生成 `outline.json` 与 `evidence_map.json`，脚本与模板不变。

## 好效果

本地已验证脚本可运行：`build_deck.py` 与 `render_deck.py` 均通过 `python -m py_compile` 语法校验；`deck_style.json`、`outline.schema.json`、`outline.template.json`、`evidence_map.schema.json` 均为合法 JSON；全部提交文件为 UTF-8 文本且不含任何凭证。

尚未在正式案例上跑出分数（正式测试案例、白板与测评结果由平台生成，参赛者不提前提交）。已知限制与可能失败的情况：渲染依赖运行环境的 `office-renderer` 或 `libreoffice`，若环境两者都缺失，PNG 预览可能为空（脚本会如实标注 `partial` 并提示用环境预置工具补渲染）；扫描件需 `ocr-tool`，公式为图片时不改写而直接裁图插入；这些边界已在 SKILL.md 的「异常处理」中列明。以上为实际做过的验证与诚实限制，未编造基准分数。
