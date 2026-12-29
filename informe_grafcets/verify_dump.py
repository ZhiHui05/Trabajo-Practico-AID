# -*- coding: utf-8 -*-
"""Dump PDF text per page and rasterize all pages for visual inspection."""
import os, sys, json
import pymupdf

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, "GRAFCETs_Trabajo_Elevator_LZH_MMC.pdf")
OUT = os.path.join(ROOT, "informe_grafcets", "verify_pages")
os.makedirs(OUT, exist_ok=True)

doc = pymupdf.open(PDF)
print("pages:", doc.page_count, "metadata:", doc.metadata)
for i, page in enumerate(doc, 1):
    w, h = page.rect.width, page.rect.height
    text = page.get_text("text")
    with open(os.path.join(OUT, f"page_{i:02d}.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    pix = page.get_pixmap(dpi=120)
    pix.save(os.path.join(OUT, f"page_{i:02d}.png"))
    print(f"page {i}: {w:.1f}x{h:.1f} chars={len(text)} blocks={len(page.get_text('blocks'))} images={len(page.get_images(full=True))} drawings={len(page.get_drawings())}")

# Also dump text blocks with bboxes to JSON for geometry checks
blocks = {}
for i, page in enumerate(doc, 1):
    blocks[i] = []
    for b in page.get_text("blocks"):
        x0, y0, x1, y1, txt, bno, btype = b
        blocks[i].append({"bbox": [round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)],
                          "text": txt.strip(), "type": btype})
with open(os.path.join(OUT, "blocks.json"), "w", encoding="utf-8") as f:
    json.dump(blocks, f, ensure_ascii=False, indent=1)
print("done")
