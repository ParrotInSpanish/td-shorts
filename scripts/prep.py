#!/usr/bin/env python3
"""Prep the cut clips of one episode for the crimson vertical look.

  python3 -I prep.py WORK [name ...] [--aspect 16:9] [--no-boxed] [--no-lower-third] [--host w:h:x:y] [--montage w:h:x:y]

--aspect 16:9 makes a landscape 1920x1080 edit in the same look (the td-vod intro): the host box keeps the show's own
layout (nothing to fit into a narrow crop), the rest is the same. Also set by TD_ASPECT=16:9.

For each WORK/clips/<name>.mp4 (all of them when no name is given):
  1. find where the show is in a boxed layout: the host in a small box beside a panel ("host"), or a news montage /
     played clip with no host ("montage"); everything else is the host full frame
  2. write WORK/vertical/<name>.mp4: lower-third bar hidden by smearing the rows above it (not cropped, so the host
     keeps headroom), the host box fitted to the 9:16 crop's width during host stretches, the montage picture
     enlarged to full frame during montage stretches
  3. run the per-clip pipeline on it (transcript, re-timing, plan, face track; crimson palette, no generated music)
  4. bake video.graded.mp4 in the edit folder: studio blue desaturated, ember-noir grade, soft fade at the bottom
Writes WORK/layout.json: per clip slug, [kind, start, end] in clip seconds (kind host | montage).

The box positions and the "full frame" test (the blue studio backdrop in the top-left corner) are The Trumpet Daily's
2026 layout. For another show: --no-boxed, or pass --host / --montage after measuring a frame; --no-lower-third when
there is no bar. Look at a frame of each layout before trusting it on a new season.
"""
import argparse, glob, json, os, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("names", nargs="*")
ap.add_argument("--no-boxed", action="store_true"); ap.add_argument("--no-lower-third", action="store_true")
ap.add_argument("--aspect", default=os.environ.get("TD_ASPECT", "9:16"), choices=["9:16", "16:9"])
ap.add_argument("--host", default="472:704:92:154"); ap.add_argument("--montage", default="1468:826:224:58")
a = ap.parse_args()
WORK = os.path.abspath(os.path.expanduser(a.work)); os.environ["TD_SHORTS_WORK"] = WORK
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from td_common import SKILL, LT, EDITS, GRADE, slug_of, LOOK_NAME, TEACHINGS  # noqa: E402
WIDE = a.aspect == "16:9"
OUT = os.path.join(WORK, "wide" if WIDE else "vertical"); os.makedirs(OUT, exist_ok=True)


def classify(f):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", "fps=4,scale=96:54", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    n = len(raw) // (96 * 54 * 3); kinds = []
    for i in range(n):
        fr = raw[i * 96 * 54 * 3:(i + 1) * 96 * 54 * 3]
        def blue(x0, x1, y0, y1):
            c = t = 0
            for y in range(y0, y1):
                for x in range(x0, x1):
                    o = (y * 96 + x) * 3; t += 1; c += fr[o + 2] - fr[o] > 40
            return c / t
        if blue(1, 6, 1, 5) > 0.6: kinds.append("full")
        elif blue(6, 26, 9, 14) > 0.3: kinds.append("host")     # sky behind the host inside his box
        else: kinds.append("montage")
    spans, i = [], 0
    while i < n:
        j = i
        while j < n and kinds[j] == kinds[i]: j += 1
        spans.append([kinds[i], i / 4, j / 4]); i = j
    out = []                                                   # a blip shorter than 0.5 s joins its neighbour
    for k, s, e in spans:
        if out and (e - s < 0.5 or out[-1][0] == k): out[-1][2] = e
        else: out.append([k, s, e])
    return [[k, round(s, 2), round(e, 2)] for k, s, e in out if k != "full"]


def prep(name):
    src = os.path.join(WORK, "clips", name + ".mp4"); dst = os.path.join(OUT, name + ".mp4")
    spans = [] if a.no_boxed else classify(src)
    if WIDE: spans = [sp for sp in spans if sp[0] == "montage"]   # 16:9: the host box stays in the show's own layout
    en = lambda kind: "+".join(f"between(t,{s},{e})" for k, s, e in spans if k == kind)
    fc = "[0:v]scale=1920:1080,setsar=1,split=3[x][h][m];"
    fc += "[x]null[base];" if a.no_lower_third else "[x]split[xa][xb];[xb]crop=1920:26:0:862,scale=1920:218:flags=bilinear,gblur=sigma=14[xc];[xa][xc]overlay=0:862[base];"
    fc += f"[h]crop={a.host},scale=608:-2,pad=1920:1080:656:0:black[hb];[m]crop={a.montage},scale=1920:1080[mb];"
    fc += f"[base][hb]overlay=0:0:enable='{en('host') or '0'}'[o1];[o1][mb]overlay=0:0:enable='{en('montage') or '0'}'[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "copy", dst], check=True)
    for ext in (".hook.json", ".joins.json"):
        if os.path.exists(src[:-4] + ext): subprocess.run(["cp", src[:-4] + ext, dst[:-4] + ext], check=True)
    r = subprocess.run([os.path.join(SKILL, "lt/scripts/lifeandteachings.sh"), dst, "--plan-only", "--palette", LOOK_NAME, "--no-music", "--aspect", a.aspect], capture_output=True, text=True,
                       env={**os.environ, "LT_ENGINE": os.path.join(LT, "engine")})
    print(name, "|", [l for l in r.stdout.splitlines() if l.startswith(("edl:", "facetrack:"))], r.stderr[-300:] if r.returncode else "")
    slug = slug_of(name); E = os.path.join(EDITS, slug)
    if not os.path.exists(E + "/edl.json"): sys.exit(f"prep failed for {name}: no edl.json in {E}\n{r.stdout[-600:]}\n{r.stderr[-600:]}")
    if "faceTrack" not in json.load(open(E + "/edl.json")): print("  ! no face track in the edl: the crop will not follow the host (run lt/scripts/facetrack.py on the edit folder)")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", E + "/video.mp4", "-i", os.path.join(SKILL, "assets/bottom-fade.png"), "-filter_complex",
                    "[0:v]" + ("" if TEACHINGS else "huesaturation=colors=b+c:saturation=-0.7:strength=1.4,") + f"{GRADE}[g];[1:v]format=rgba,colorchannelmixer=aa={0.45 if WIDE else 1}[f];[g][f]overlay=0:0,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "copy", "-movflags", "+faststart", E + "/video.graded.mp4"], check=True)
    print("  edit folder:", E)
    return spans


names = a.names or sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(WORK, "clips", "*.mp4")))
if not names: sys.exit(f"no clips in {WORK}/clips: cut them first (lt/scripts/cut_clips.py)")
p = os.path.join(WORK, "layout.json")
for nme in names:
    spans = prep(nme); print("  spans:", spans, flush=True)
    allspans = json.load(open(p)) if os.path.exists(p) else {}     # re-read right before writing: two sessions may prep at once
    allspans[slug_of(nme)] = spans; json.dump(allspans, open(p, "w"), indent=1)
print("prep done")
