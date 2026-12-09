#!/usr/bin/env python3
"""Stills for checking before a render: one frame late in every cut-away and one per accented talking-head caption
(at its last frame, to prove no text is cut off), then one contact sheet per clip.

  python3 -I mkstills.py WORK slug [slug ...]      -> WORK/stills/<slug>-NN-<kind>.png, WORK/stills/sheet-<slug>.jpg

One Remotion CLI call per still, three at a time (stills.cjs timed out loading the bundle on 2026-11-24).
An image scene under 2 s never finishes its brush reveal: its still shows a faint drawing. Merge short scenes.
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
WORK = os.path.abspath(os.path.expanduser(sys.argv[1])); os.environ["TD_SHORTS_WORK"] = WORK
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from td_common import LT, EDITS  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
E = os.path.join(LT, "engine"); OUT = os.path.join(WORK, "stills"); os.makedirs(OUT, exist_ok=True)
lines = []
for slug in sys.argv[2:]:
    for f in os.listdir(OUT):
        if f.startswith(slug + "-") and f.endswith(".png"): os.remove(os.path.join(OUT, f))     # stale stills of an earlier storyboard
    e = json.load(open(f"{EDITS}/{slug}/edl.json")); fps = e.get("fps", 30); n = 0
    cs = e["cutaways"]
    for c in cs:
        t = c["start"] + 0.8 * (c["end"] - c["start"]); lines.append((slug, f"{slug}-{n:02d}-{c['type']}", int(t * fps))); n += 1
    cov = lambda t: any(c["start"] <= t < c["end"] for c in cs)
    for g in e["captions"]:
        if g["style"] != "plain" and not cov(g["end"] - 0.05):
            lines.append((slug, f"{slug}-{n:02d}-th", int((g["end"] - 0.05) * fps))); n += 1


def one(l):
    slug, name, fr = l
    cmd = ["npx", "remotion", "still", "src/index.ts", "edit-" + slug, os.path.join(OUT, name + ".png"), "--frame", str(fr), "--log", "error"]
    for attempt in (1, 2):     # a still can hang at 0% CPU when several start at once (2026-12-08): stop it and try once more
        try:
            r = subprocess.run(cmd, cwd=E, capture_output=True, text=True, timeout=150)
            if r.returncode == 0: return
            err = r.stderr[-200:]
        except subprocess.TimeoutExpired:
            err = "timed out after 150 s"
    print("FAIL", name, err)


with ThreadPoolExecutor(3) as ex: list(ex.map(one, lines))
for slug in sys.argv[2:]:
    fs = sorted(f for f in os.listdir(OUT) if f.startswith(slug + "-") and f.endswith(".png"))
    e = json.load(open(f"{EDITS}/{slug}/edl.json"))
    w, h, cols = (270, 480, 8) if e.get("height", 1920) > e.get("width", 1080) else (480, 270, 5)   # 9:16 or the 16:9 intro
    rows = (len(fs) + cols - 1) // cols
    sh = Image.new("RGB", (w * cols, (h + 20) * max(1, rows)), "white"); dr = ImageDraw.Draw(sh)
    for i, f in enumerate(fs):
        im = Image.open(os.path.join(OUT, f)).convert("RGB").resize((w, h)); x, y = (i % cols) * w, (i // cols) * (h + 20)
        sh.paste(im, (x, y + 20)); dr.text((x + 3, y + 3), f[len(slug) + 1:-4], fill="red")
    sh.save(os.path.join(OUT, f"sheet-{slug}.jpg"), quality=82); print("sheet", os.path.join(OUT, f"sheet-{slug}.jpg"), len(fs))
