# -*- coding: utf-8 -*-
"""根据页级大纲 JSON 与模板样式，生成可编辑的 .pptx 演示文件。

调用方式：
    python build_deck.py --outline outline.json --style deck_style.json --out deck.pptx

依赖：python-pptx（运行时若缺失请先 `pip install python-pptx`）。
仅生成可编辑演示文件，不负责渲染；渲染请用 render_deck.py。
"""
import argparse
import json
import sys

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
except ImportError:
    sys.stderr.write("[build_deck] 缺少 python-pptx，请先执行: pip install python-pptx\n")
    sys.exit(2)


def _hex(v):
    """把 '#RRGGBB' 转成 RGBColor。"""
    v = (v or "#000000").lstrip("#")
    return RGBColor(int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))


def _add_text(slide, x, y, w, h, runs, size, color, bold=False, align=PP_ALIGN.LEFT, font=None):
    """在 slide 上放一个文本框，runs 为字符串或 [(text, bold), ...]。"""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    if isinstance(runs, str):
        runs = [(runs, bold)]
    first = True
    for text, b in runs:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size)
        r.font.bold = b
        r.font.color.rgb = color
        if font:
            r.font.name = font
    return box


def _blank(slide):
    """清掉默认占位符，留白板手动排。"""
    for ph in list(slide.placeholders):
        sp = ph._element
        sp.getparent().remove(sp)


def _footer(slide, style, page_no, total, deck_title):
    """按模板规则加页脚（页码 + 标题缩写）。"""
    foot = style.get("footer", {})
    y = style.get("height", 7.5) - 0.5
    left = _add_text(slide, 0.4, y, 7.0, 0.4, foot.get("left_text", ""), foot.get("size", 10), _hex(foot.get("color", "#888888")))
    right = _add_text(slide, 9.6, y, 2.0, 0.4, foot.get("right_text", "").format(page=page_no, total=total), foot.get("size", 10), _hex(foot.get("color", "#888888")), align=PP_ALIGN.RIGHT)


def build(outline, style, out_path):
    prs = Presentation()
    prs.slide_width = Inches(style.get("width", 13.333))
    prs.slide_height = Inches(style.get("height", 7.5))
    blank_layout = prs.slide_layouts[6]  # 完全空白版式，保证可编辑且不受母版占位符干扰

    colors = style.get("colors", {})
    fonts = style.get("fonts", {})
    deck = outline.get("deck", {})
    deck_title = deck.get("title", "Academic Presentation")
    slides = outline.get("slides", [])
    total = len(slides)

    for i, s in enumerate(slides):
        slide = prs.slides.add_slide(blank_layout)
        stype = s.get("type", "content")
        title = s.get("title", "")
        claim = s.get("claim", "")
        bullets = s.get("bullets", [])
        notes = s.get("notes", "")
        image = s.get("image_path")

        if stype == "title":
            _add_text(slide, 0.8, 2.6, 11.7, 1.2, deck_title, fonts.get("title_size", 40), _hex(colors.get("title", "#1F3864")), bold=True, align=PP_ALIGN.CENTER, font=fonts.get("heading"))
            if s.get("subtitle"):
                _add_text(slide, 0.8, 4.0, 11.7, 0.6, s.get("subtitle", ""), fonts.get("subtitle_size", 20), _hex(colors.get("body", "#333333")), align=PP_ALIGN.CENTER, font=fonts.get("body"))
            if s.get("author"):
                _add_text(slide, 0.8, 5.2, 11.7, 0.5, s.get("author", ""), fonts.get("body_size", 14), _hex(colors.get("muted", "#666666")), align=PP_ALIGN.CENTER, font=fonts.get("body"))
        elif stype == "section":
            _add_text(slide, 0.8, 3.0, 11.7, 1.0, title, fonts.get("section_size", 32), _hex(colors.get("title", "#1F3864")), bold=True, align=PP_ALIGN.CENTER, font=fonts.get("heading"))
            if claim:
                _add_text(slide, 0.8, 4.3, 11.7, 0.8, claim, fonts.get("body_size", 16), _hex(colors.get("body", "#333333")), align=PP_ALIGN.CENTER, font=fonts.get("body"))
        else:
            # 标题行
            _add_text(slide, 0.6, 0.4, 12.1, 0.9, title, fonts.get("title_size", 28), _hex(colors.get("title", "#1F3864")), bold=True, font=fonts.get("heading"))
            y = 1.5
            # 主张（claim）
            if claim:
                _add_text(slide, 0.6, y, 12.1, 0.7, claim, fonts.get("claim_size", 20), _hex(colors.get("accent", "#2E74B5")), bold=True, font=fonts.get("body"))
                y += 0.85
            # 要点（bullets）
            for b in bullets:
                _add_text(slide, 0.8, y, 11.6, 0.55, "• " + b, fonts.get("body_size", 18), _hex(colors.get("body", "#333333")), font=fonts.get("body"))
                y += 0.55
            # 图表引用标注（证据页）
            refs = s.get("figure_refs", [])
            if refs:
                _add_text(slide, 0.6, y + 0.15, 12.1, 0.5, "证据: " + ", ".join(refs), fonts.get("ref_size", 13), _hex(colors.get("muted", "#666666")), font=fonts.get("body"))
                y += 0.7
            # 图片占位（若提供裁出的图）
            if image:
                try:
                    slide.shapes.add_picture(image, Inches(0.8), Inches(min(y, 5.5)), height=Inches(2.8))
                except Exception as e:
                    sys.stderr.write("[build_deck] 图片插入失败: %s\n" % e)

        _footer(slide, style, i + 1, total, deck_title)
        if notes:
            slide.notes_slide.notes_text_frame.text = notes

    prs.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser(description="生成可编辑 .pptx 演示文件")
    ap.add_argument("--outline", required=True, help="页级大纲 JSON 路径")
    ap.add_argument("--style", required=True, help="模板样式 JSON 路径")
    ap.add_argument("--out", required=True, help="输出 .pptx 路径")
    args = ap.parse_args(argv)

    with open(args.outline, encoding="utf-8") as f:
        outline = json.load(f)
    with open(args.style, encoding="utf-8") as f:
        style = json.load(f)

    path = build(outline, style, args.out)
    print(json.dumps({"status": "ok", "deck": path, "slides": len(outline.get("slides", []))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
