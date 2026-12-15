# -*- coding: utf-8 -*-
"""把可编辑 .pptx 渲染成 PDF 与逐页 PNG 预览，并做基础校验。

调用方式：
    python render_deck.py --deck deck.pptx --out /app/output

渲染顺序（优先用环境预置工具，失败自动回退）：
  1. office-renderer 工具（运行时由 harness 提供时直接调用）
  2. libreoffice / soffice --headless --convert-to pdf
  PDF -> PNG：pdf-render-tool / pdftoppm / mutool draw，取首个可用。

输出：preview.pdf 与 previews/slide-01.png ...，并打印校验摘要。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def _run(cmd):
    """运行命令，成功返回 (True, stdout)，失败返回 (False, stderr)。"""
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600)
        if p.returncode == 0:
            return True, p.stdout.decode("utf-8", "ignore")
        return False, p.stderr.decode("utf-8", "ignore")
    except Exception as e:
        return False, str(e)


def to_pdf(deck, out_dir):
    """把 pptx 转成 pdf，返回 pdf 路径或 None。"""
    pdf = os.path.join(out_dir, "preview.pdf")
    # 1) office-renderer（若作为可执行命令存在）
    for exe in ("office-renderer", "office_renderer"):
        if shutil.which(exe):
            ok, msg = _run([exe, deck, "--out", pdf])
            if ok:
                return pdf
            sys.stderr.write("[render_deck] office-renderer 失败: %s\n" % msg[:200])
    # 2) libreoffice / soffice
    for exe in ("libreoffice", "soffice"):
        if shutil.which(exe):
            ok, msg = _run([exe, "--headless", "--convert-to", "pdf", "--outdir", out_dir, deck])
            if ok:
                # libreoffice 会以 deck 同名生成 pdf
                base = os.path.splitext(os.path.basename(deck))[0] + ".pdf"
                generated = os.path.join(out_dir, base)
                if os.path.exists(generated):
                    if generated != pdf:
                        shutil.move(generated, pdf)
                    return pdf
            sys.stderr.write("[render_deck] %s 失败: %s\n" % (exe, msg[:200]))
    return None


def pdf_to_png(pdf, out_dir):
    """把 pdf 逐页转 png，返回 png 路径列表。"""
    png_dir = os.path.join(out_dir, "previews")
    os.makedirs(png_dir, exist_ok=True)
    # pdf-render-tool 作为命令时
    for exe in ("pdf-render-tool", "pdf_render_tool"):
        if shutil.which(exe):
            ok, _ = _run([exe, pdf, "--outdir", png_dir])
            if ok:
                return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    # pdftoppm
    if shutil.which("pdftoppm"):
        prefix = os.path.join(png_dir, "slide")
        ok, _ = _run(["pdftoppm", "-png", "-r", "110", pdf, prefix])
        if ok:
            return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    # mutool
    if shutil.which("mutool"):
        ok, _ = _run(["mutool", "draw", "-o", os.path.join(png_dir, "slide-%d.png"), "-r", "110", pdf])
        if ok:
            return sorted(f for f in os.listdir(png_dir) if f.endswith(".png"))
    # PyMuPDF 兜底
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(pdf)
        out = []
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=110)
            name = "slide-%02d.png" % (i + 1)
            pix.save(os.path.join(png_dir, name))
            out.append(name)
        return out
    except ImportError:
        pass
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description="渲染 pptx 为 PDF/PNG 预览")
    ap.add_argument("--deck", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    pdf = to_pdf(args.deck, args.out)
    if not pdf:
        print(json.dumps({"status": "failed", "reason": "无法渲染 PDF：未找到 office-renderer / libreoffice，请用环境预置的 office-renderer 工具手动渲染"}, ensure_ascii=False))
        return 1

    pngs = pdf_to_png(pdf, args.out)
    summary = {
        "status": "ok" if pngs else "partial",
        "preview_pdf": pdf,
        "previews": [os.path.join("previews", f) for f in pngs],
        "png_count": len(pngs),
        "note": "PNG 预览缺失时请用环境预置的 pdf-render-tool 补渲染",
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
