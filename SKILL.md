---
name: paper-to-academic-deck
description: "把一篇科研论文转成结构清楚、证据可追溯、可编辑并符合模板的学术汇报 PPT。从论文提取问题/方法/证据/结论/限制形成叙事主线，设计页级主张与图表引用，按模板生成可编辑 pptx 与讲稿备注，保留每页的论文定位并导出 PDF/PNG 渲染预览，最后输出含 case_id 与全部 output_contract 字段的 result.json。适用于给定固定论文、模板、听众/时长/页数约束的学术汇报任务，不负责精读结论生成、科研绘图美化与学术润色。"
---

# 论文转学术 PPT Skill

## 何时使用

当你需要把一篇论文（或研究材料，通常是 PDF）转成一份**可在真实科研流程中交付的学术汇报**时使用：输入是一篇论文 + 一份案例约束（模板、听众、时长、页数上限、`output_contract`），输出是一份可编辑的演示文件（`.pptx`）+ 逐页讲稿/备注 + 页级证据映射 + 渲染预览（PDF/PNG）+ 结构化 `result.json`。

本 Skill 只负责「论文内容如何变成可讲、可核验、可编辑的学术 PPT」这条链路。它**不负责**：论文精读结论的生成、科研绘图本身的图形设计与美化、学术写作润色。

## 核心红线（违反即失败）

1. **重组叙事，不逐段切块**：主线必须与论文自身贡献一致（问题 → 方法 → 证据 → 结论 → 限制），按叙事骨架排页序，**禁止**把摘要、引言、方法、结果的段落按顺序贴进页面。
2. **证据必须可回溯**：每一页的主张都要挂到论文里具体的图（Fig.）、表（Table）、公式（Eq.）、章节或页码，编号与正文引用严格一致，**禁止**张冠李戴。
3. **不改写事实**：数字、单位、方法名、结论表述必须与论文原文一致，逐字搬运关键数值；**禁止**把示意图（schematic）当实验数据、把他人结果当本文结果。
4. **讲解备注与页面文字分离**：备注讲「过渡、强调点、被问到时的补充证据与条件限制」，**禁止**把页面要点重复一遍。
5. **模板约束内排版**：遵守给定模板的占位符、字号层级、配色、页脚规则；长标题换行、大表格精简或分页；**禁止**文字溢出页面，也**禁止**用自动缩放把字号压到不可读。
6. **可编辑 + 可渲染**：必须产出源文件（`.pptx`）+ 渲染预览（PDF + 至少每页一张 PNG）；字体明确嵌入或用系统自带字体，换机打开不崩版。
7. **结果如实**：`result.json` 标明 `status`、`sources`、`uncertainty`、`change_records`；不捏造基准分数、不伪造未做的检查、不虚构缺失的软件状态。
8. **页数受控**：不超过案例给定的页数上限，信息密度适配听众与时长。

## 输入与输出

### 输入（运行时）
- `/input/case.json`：含 `case_id`、论文材料路径、模板/听众/时长/页数上限、以及 `output_contract`（本案例要求 `result.json` 返回的字段清单，**必须逐项读取并填全**）。
- `task.md`：任务说明。
- 论文 PDF（原始文件，用 `pdf-text-tool` 读取，若为扫描件用 `ocr-tool`）。

### 输出（写入 `/app/output`）
- `deck.pptx`：可编辑演示文件（页级结构、主张、图表、讲稿备注、模板结果）。
- `preview.pdf` + `previews/slide-01.png ...`：渲染预览。
- `evidence_map.json`：页级证据映射（每页 → 论文图/表/章节/页码/原句）。
- `outline.json`：页级大纲（主张、要点、图表引用、备注要点）。
- `result.json`：含 `case_id` + `output_contract` 全部字段 + 状态/来源/不确定性/修改记录。

## 完整流程 S0–S7

### S0 读取输入与论文
1. 读 `/input/case.json`，记录 `case_id`、论文路径、`output_contract` 字段清单、听众/时长/页数上限、模板要求。
2. 用 `pdf-text-tool` 提取论文全文；若论文为扫描件（提取结果几乎为空或大量乱码），改用 `ocr-tool`。
3. 记录论文元数据：标题、作者、期刊/会议、年份、DOI（若有）。
4. 若 PDF 加密无法读取：如实记录，转异常处理（见「异常处理」），不猜测内容。

### S1 主线提取（叙事骨架）
从论文中提取并写成一条可讲的故事线，区分**主结论**与**支撑细节**：
- **Hook**：这个领域/问题为什么重要。
- **Gap**：已有工作的缺口（论文明确指出的 limitation of prior work）。
- **RQ**：本文要解决的研究问题（用论文原句或忠实转写）。
- **Method**：核心做法（方法名、关键设计、必要条件）。
- **Results**：关键证据（挂具体图/表编号，保留数字与单位）。
- **Conclusion**：本文结论（与 RQ 对应）。
- **Limitation**：论文自己承认的限制。
- **Takeaway**：对听众的一句话意义。

判断标准：读一遍这条故事线，应能独立讲清「本文做了什么、凭什么、为什么重要」，而不是「摘要里写了什么」。

### S2 页级大纲
把叙事骨架映射为页序，**一页一个主张（claim）**：
- 每页：一个 `claim`（一句话主张）+ `bullets`（≤5 条，短语化，非整句）+ `figure_refs`（该页引用的图/表/公式）+ `notes`（讲解备注要点）。
- 页型：`title`（封面）、`section`（章节分隔）、`content`（内容页）、`evidence`（证据页，直接展示图表）、`conclusion`（结论/致谢）。
- 控制信息密度：单页标题 ≤ 12 字（中文）或 ≤ 8 词（英文）；单条 bullet ≤ 18 字（中文）或 ≤ 12 词（英文）；超长自动换行而非缩小字号。

### S3 证据映射（页级回溯）
为每一页建立 `evidence_map.json` 记录，每页一条：
```json
{
  "slide_id": "slide-3",
  "claim": "本文方法在 X 数据集上把误差降到 4.2%",
  "source": {"figure": "Fig. 3", "table": null, "equation": null, "section": "Results / §4.2", "page": 7},
  "quote": "原句摘录（逐字）",
  "numbers_verbatim": ["4.2%", "n=120"],
  "ref_consistent": true
}
```
**校验**：该页引用的 `Fig./Table/Eq.` 编号必须真实存在于论文，且与正文引用一致；原句摘录逐字保留，不增删数字与单位。

### S4 排版生成
用 `resources/build_deck.py` 按 `resources/deck_style.json` 的模板规则生成 `.pptx`：
```
python resources/build_deck.py --outline outline.json --style resources/deck_style.json --out /app/output/deck.pptx
```
脚本职责：16:9 页面、标题页/内容页/证据页/结论页、字号层级（标题/正文/页脚）、配色、页脚（页码 + 标题缩写）、逐页 speaker notes、图片占位符（图表由 AI 用 `pdf-render-tool` 从论文裁出后插入）。

### S5 渲染校验
用 `resources/render_deck.py` 导出 PDF + PNG 预览：
```
python resources/render_deck.py --deck /app/output/deck.pptx --out /app/output
```
脚本优先调用环境预置的 `office-renderer`，回退到 `libreoffice --headless --convert-to pdf`；再用 `pdf-render-tool` 或 `pdftoppm` 把 PDF 每页转 PNG。**校验项**：文字无溢出、图表无裁切、字体未被替换、页脚完整、页数不超过上限。发现问题则回 S2/S4 修正。

### S6 生成 result.json
读 `/input/case.json` 的 `output_contract`，**逐项填全**所有必需字段，并额外附带：
```json
{
  "case_id": "<来自 case.json>",
  "status": "ok | partial | failed",
  "artifacts": {"deck": "deck.pptx", "preview_pdf": "preview.pdf", "previews": ["previews/slide-01.png"], "evidence_map": "evidence_map.json", "outline": "outline.json"},
  "sources": ["<论文标题/路径>"],
  "uncertainty": ["<哪页证据较弱或需人工核对>"],
  "change_records": [{"what": "...", "why": "..."}]
}
```
**注意**：`result.json` 里 `output_contract` 要求的字段必须与 case.json 定义完全一致，不能漏字段、不能改字段名。

### S7 自检与交付
- 用 `pdf-text-tool` 反读导出的 `preview.pdf`，确认文字可复制（字体嵌入成功）、页序正确。
- 逐页核对：主张 ↔ 证据 ↔ 备注 ↔ 页脚，全部对应。
- 确认 `result.json` 可被 `python -c "import json; json.load(open('result.json'))"` 解析。
- 如实写入运行状态、来源、不确定性与修改记录后交付。

## 异常处理

| 情况 | 处置 |
|---|---|
| PDF 加密/损坏 | 记录 `status=failed`，注明「无法读取原文，未猜测内容」，不硬编数据 |
| 扫描件无文本层 | 用 `ocr-tool` 识别；仍失败则标注 `uncertainty` 并只交付可确定部分 |
| 公式为图片 | 不 OCR 改写公式，用 `pdf-render-tool` 裁出公式图插入页面，标注来源页码 |
| 图表无法提取 | 用 `pdf-render-tool` 按页/区域裁出对应图，保留原始编号与图注 |
| 模板占位符不足 | 复用现有占位符，不删除模板页脚/配色；在 `change_records` 说明 |
| 字体缺失 | 用 `font-discovery` 查找可用字体，回退到同族/系统字体，换机仍可渲染 |
| 页数超限 | 优先合并支撑细节页、精简 bullets，保留主线必需页；不缩小字号硬塞 |
| 库缺失（python-pptx 等） | `pip install python-pptx`；仍失败则记录 `status=partial` 并保留 outline/evidence_map 文本成果 |

## 自检清单（交付前逐项打勾）

- [ ] 主线与论文贡献一致，不是段落顺序搬运
- [ ] 每页一个主张，页序可独立讲通
- [ ] 每页图表编号与论文正文引用一致
- [ ] 数字、单位、方法名、结论逐字一致
- [ ] 讲解备注与页面文字不重复
- [ ] 模板字号/配色/页脚未被覆盖
- [ ] `.pptx` 可打开可编辑，PDF/PNG 预览已生成
- [ ] 字体嵌入或已声明回退字体
- [ ] `result.json` 含 `case_id` + 全部 `output_contract` 字段，可被解析
- [ ] 未写入任何凭证/API Key

## 最小调用示例（示意，非正式案例结果）

```bash
# 1. 提取论文文本
pdf-text-tool extract --input paper.pdf --output /app/work/paper.txt
# 2. 生成页级大纲（由 AI 按 S1-S3 编写 outline.json 与 evidence_map.json）
# 3. 生成可编辑 deck
python resources/build_deck.py --outline outline.json --style resources/deck_style.json --out /app/output/deck.pptx
# 4. 渲染预览
python resources/render_deck.py --deck /app/output/deck.pptx --out /app/output
# 5. 写 result.json（按 case.json 的 output_contract 填全字段）
```

以上输入/输出均为示意，正式运行时以 `/input/case.json` 与 `task.md` 为准。
