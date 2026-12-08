#!/usr/bin/env python3
"""Render scripture cards (verse + reference + translation on the paper) as 1080x1920 stills.

  python3 -I scripture_cards.py <cards.json> <out_dir> [--variant A]

cards.json: [{"ref": "Proverbs 28:26", "text": "He that trusteth in his own heart is a fool", "partial": "end",
              "version": "Amplified Bible", "key": "is a fool"}, ...]
  ref      the reference as it should read on the card
  text     King James Version wording unless the speaker names another translation (then set "version" and use
           the wording he read). Check KJV wording against a Bible, never from memory alone.
  partial  when the speaker quotes only part of the verse, give just that part in "text" and say where it was cut:
           "start" (words dropped before it), "end" (after it) or "both". The card then reads "...quote..."
           in quotation marks. Leave it out for a whole verse.
  version  translation label; default "King James Version"
  key      only for layout B: the phrase lifted out large
Layouts: A reference first (the house default), B key phrase, C centred. Writes NN-<reference>.png per card and
a contact sheet cards.jpg to <out_dir>.
"""
import argparse, json, os, re, subprocess, sys

KEEP_CAP = ("I", "God", "LORD", "O", "Lord")

def card_text(c):
    t = " ".join(c["text"].split())
    p = c.get("partial")
    if not p: return t
    t = t.rstrip(" :;,")
    if p in ("start", "both") and t.split()[0] not in KEEP_CAP: t = t[0].lower() + t[1:]
    return "“" + ("..." if p in ("start", "both") else "") + t + ("..." if p in ("end", "both") else "") + "”"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cards"); ap.add_argument("out"); ap.add_argument("--variant", default="A", choices=["A", "B", "C"])
    a = ap.parse_args()
    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); engine = os.path.join(skill, "engine")
    slug = "scripture-cards"; d = os.path.join(engine, "public", "edits", slug); os.makedirs(d, exist_ok=True)
    cards = json.load(open(a.cards)); cuts, jobs, t = [], [], 0
    for i, c in enumerate(cards):
        cut = {"type": "scripture", "start": t, "end": t + 2, "ref": c["ref"], "text": card_text(c), "variant": c.get("variant", a.variant), "transIn": "cut", "transOut": "cut"}
        for k in ("version", "key"):
            if c.get(k): cut[k] = c[k]
        cuts.append(cut)
        name = f"{i + 1:02d}-" + re.sub(r"[^a-z0-9]+", "-", c["ref"].lower()).strip("-") + ("-" + re.sub(r"[^a-z0-9]+", "-", c["version"].lower()).strip("-") if c.get("version") else "")
        jobs.append(f"{slug} {name} {int((t + 1.5) * 30)}"); t += 3
    edl = {"version": 1, "video": "video.mp4", "fps": 30, "width": 1080, "height": 1920, "duration": t, "src": {"width": 1920, "height": 1080, "duration": t},
           "palette": "teachings", "grain": 0.2, "animSlow": 1.6, "hud": False, "scribble": True, "depthShapes": True, "onTwos": True, "crt": 1, "sfx": False,
           "handle": None, "font": "tablet", "calm": True, "board": False, "snapText": True, "segments": [], "captions": [], "cutaways": cuts}
    json.dump(edl, open(os.path.join(d, "edl.json"), "w"), indent=1)
    gen = os.path.join(engine, "src", "edits.generated.ts"); s = open(gen).read()
    slugs = json.loads(re.search(r"= (\[.*\]);", s).group(1))
    if slug not in slugs: open(gen, "w").write("export const EDITS: string[] = " + json.dumps([slug] + slugs) + ";\n")  # first, so it is never the "latest" edit
    out = os.path.abspath(a.out); os.makedirs(out, exist_ok=True); lst = os.path.join(d, "stills.txt"); open(lst, "w").write("\n".join(jobs) + "\n")
    r = subprocess.run(["node", os.path.join(skill, "scripts", "stills.cjs"), engine, lst, out, "4"], cwd=engine, env={**os.environ, "NODE_PATH": os.path.join(engine, "node_modules")}, capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-400:])
    cols = min(6, len(cards)); rows = (len(cards) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-pattern_type", "glob", "-i", os.path.join(out, "[0-9][0-9]-*.png"), "-vf", f"scale=360:-1,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "3", os.path.join(out, "cards.jpg")])
    print(f"scripture cards: {len(cards)} card(s) -> {out}")
