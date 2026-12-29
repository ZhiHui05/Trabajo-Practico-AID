# -*- coding: utf-8 -*-
"""Crop a region of a rasterized page for zoomed visual inspection.
Usage: python verify_crop.py page outname x0 y0 x1 y1 [scale]  (fractions of w/h or pixels if >1)
"""
import sys, os
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "informe_grafcets", "verify_pages")

def main():
    page = int(sys.argv[1]); outname = sys.argv[2]
    x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]]
    scale = float(sys.argv[7]) if len(sys.argv) > 7 else 1.6
    src = Image.open(os.path.join(OUT, f"page_{page:02d}.png"))
    w, h = src.size
    if max(x0, y0, x1, y1) <= 1.5:
        box = (int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h))
    else:
        box = (int(x0), int(y0), int(x1), int(y1))
    im = src.crop(box)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    dst = os.path.join(OUT, outname)
    im.save(dst)
    print(dst, im.size)

main()
