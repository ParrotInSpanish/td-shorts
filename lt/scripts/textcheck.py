#!/usr/bin/env python3
"""Check that no text or drawing is cut off in the paper scenes of an edit.

  python3 -I textcheck.py <edit_dir> [--every 0.5] [--keep]

Two things used to cut text: (1) a text layer's scanline mask clipping at the layer's box (fixed in the engine with
mask-clip: no-clip, so text may leave its box), and (2) content running off the frame. This checks (2) on real
renders: it samples every paper scene once the camera has settled (and again at its last frame), renders the stills
in one pass, and looks for ink-, accent- or red-coloured pixels in a thin strip along the left, right and top edges
of the frame, above the board line. Anything there is text or a drawing touching the edge of the picture.
Exit code 1 if something is cut; flagged frames are saved to <edit_dir>/textcheck/.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from PIL import Image

ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--every", type=float, default=0.5); ap.add_argument("--keep", action="store_true")
a = ap.parse_args()
d = os.path.abspath(a.dir); slug = os.path.basename(d)
skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); engine = os.path.join(skill, "engine")
e = json.load(open(os.path.join(d, "edl.json"))); fps = e["fps"]
PAPER = ("statcard", "list", "banner", "object", "chart", "quote", "bubbles", "scripture")
SETTLE = 1.6  # the camera move into a scene takes 44 frames
jobs = []
for i, c in enumerate(c for c in sorted(e["cutaways"], key=lambda c: c["start"]) if c["type"] in PAPER):
    t = c["start"] + SETTLE
    ts = []
    while t < c["end"] - 0.12: ts.append(t); t += a.every
    if c["end"] - c["start"] > SETTLE: ts.append(c["end"] - 0.1)
    for t in ts: jobs.append((f"s{i:02d}-{c['type']}-{t:06.2f}", int(t * fps), c))
if not jobs: print("textcheck: no paper scenes"); sys.exit(0)
tmp = tempfile.mkdtemp(prefix="textcheck-"); lst = os.path.join(tmp, "list.txt")
open(lst, "w").write("".join(f"{slug} {n} {f}\n" for n, f, _ in jobs))
r = subprocess.run(["node", os.path.join(skill, "scripts", "stills.cjs"), engine, lst, os.path.join(tmp, "out"), "4"], cwd=engine,
                   env={**os.environ, "NODE_PATH": os.path.join(engine, "node_modules")}, capture_output=True, text=True)
if r.returncode != 0: print(r.stdout[-600:], r.stderr[-600:]); sys.exit(2)

def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[k:k + 2], 16) for k in (0, 2, 4))
PAL = {"teachings": ["#03658C", "#0388A6", "#96241A"]}
inks = [hexrgb(h) for h in PAL.get(e.get("palette"), ["#0C0C0C", "#03658C", "#0388A6"])]
def inked(px): return any(sum((p - q) ** 2 for p, q in zip(px[:3], k)) < 70 ** 2 for k in inks)
bad = []
for n, f, c in jobs:
    p = os.path.join(tmp, "out", n + ".png")
    if not os.path.exists(p): bad.append((n, f, "still not rendered")); continue
    im = Image.open(p).convert("RGB"); W, H = im.size
    y0, y1 = int(H * 0.035), int(H * 0.76)   # between the HUD corners and the board line
    strips = {"left edge": (0, y0, 5, y1), "right edge": (W - 5, y0, W, y1), "top edge": (int(W * 0.06), 0, int(W * 0.94), 5)}
    def count(box):
        b = im.crop(box).tobytes()
        return sum(1 for k in range(0, len(b), 3) if inked(b[k:k + 3]))
    hit = [k for k, box in strips.items() if count(box) > 30]
    if hit:
        bad.append((n, f, " + ".join(hit)))
        os.makedirs(os.path.join(d, "textcheck"), exist_ok=True); shutil.copy(p, os.path.join(d, "textcheck", n + ".png"))
if not a.keep: shutil.rmtree(tmp, ignore_errors=True)
if bad:
    print(f"textcheck: {len(bad)} of {len(jobs)} frames have text or a drawing cut off at the edge of the frame:")
    for n, f, why in bad: print(f"  frame {f} ({f / fps:.2f}s) {n}: {why}")
    print(f"  stills saved in {os.path.join(d, 'textcheck')}"); sys.exit(1)
print(f"textcheck: {len(jobs)} frames checked across the paper scenes, nothing cut off")
