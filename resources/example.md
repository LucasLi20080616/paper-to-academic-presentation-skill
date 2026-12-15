# 最小调用示例（示意，非正式案例结果）

以下为接口与完整流程的**示意示例**，输入输出均为说明用途，正式运行时以 `/input/case.json` 与 `task.md` 为准。

## 输入
- `/input/case.json`：`{"case_id": "demo-case", "paper": "/input/paper.pdf", "output_contract": {"required_fields": ["deck", "preview_pdf", "evidence_map"]}}`
- 论文 `/input/paper.pdf`

## 步骤
```bash
# S0 提取文本
pdf-text-tool extract --input /input/paper.pdf --output /app/work/paper.txt

# S1-S3 由 AI 依据 SKILL.md 编写 outline.json 与 evidence_map.json
# （识别问题/方法/证据/结论/限制 -> 页级主张 -> 证据映射）

# S4 生成可编辑 deck
python resources/build_deck.py \
  --outline /app/work/outline.json \
  --style resources/deck_style.json \
  --out /app/output/deck.pptx

# S5 渲染预览
python resources/render_deck.py \
  --deck /app/output/deck.pptx \
  --out /app/output

# S6 写 result.json（按 case.json 的 output_contract 填全字段）
```

## 示意输出（片段）
`build_deck.py` 输出：
```json
{"status": "ok", "deck": "/app/output/deck.pptx", "slides": 10}
```
`render_deck.py` 输出：
```json
{"status": "ok", "preview_pdf": "/app/output/preview.pdf", "previews": ["previews/slide-01.png"], "png_count": 10}
```

## 交付产物
- `/app/output/deck.pptx`（可编辑演示文件）
- `/app/output/preview.pdf` + `/app/output/previews/*.png`（渲染预览）
- `/app/output/evidence_map.json`（页级证据映射）
- `/app/output/outline.json`（页级大纲）
- `/app/output/result.json`（含 case_id + output_contract 字段）
