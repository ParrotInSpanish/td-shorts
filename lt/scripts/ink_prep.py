#!/usr/bin/env python3
"""Turn black-ink drawings on white (from Flow) into transparent PNGs the engine multiplies onto the paper.

  python3 -I ink_prep.py <edit_dir> name=/path/to/drawing.jpeg [name=...]

Writes <edit_dir>/media/ink/<name>.png, with its edges faded out so a drawing that runs off the picture never
ends in a hard line. Names and files are checked against the house rule
(no depictions of Christ, the cross or similar).
"""
import os, sys
from PIL import Image, ImageOps, ImageChops, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl_tools import safe_text

FEATHER = 0.07  # fraction of the shorter side faded out along every edge
edit = sys.argv[1]
d = os.path.join(edit, "media", "ink"); os.makedirs(d, exist_ok=True)
for arg in sys.argv[2:]:
    name, f = arg.split("=", 1)
    safe_text(name); safe_text(os.path.basename(f))
    g = ImageOps.autocontrast(Image.open(f).convert("L"), cutoff=1)
    alpha = g.point(lambda v: 0 if v > 225 else min(255, int((225 - v) * 1.4)))   # white paper -> transparent
    # soft edges: a drawing that runs off its picture (a sleeve, a shadow, a terrace) must not end in a hard cut line
    w, h = g.size; m = int(min(w, h) * FEATHER)
    if m > 0:
        fade = Image.new("L", (w, h), 255); dr = ImageDraw.Draw(fade)
        for k in range(m):
            v = int(255 * (k / m) ** 1.3)
            dr.rectangle([k, k, w - 1 - k, h - 1 - k], outline=v)
        alpha = ImageChops.multiply(alpha, fade)
    out = Image.new("RGBA", g.size, (3, 101, 140, 255)); out.putalpha(alpha)          # ink in the palette's deep blue
    out.save(os.path.join(d, name + ".png")); print("ink", name)
