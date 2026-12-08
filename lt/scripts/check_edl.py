#!/usr/bin/env python3
"""Check an edit against the house rules WITHOUT changing it, and print the result as JSON.

  python3 -I check_edl.py <edit dir>/edl.json

Each check: {"id", "level": "ok" | "warn" | "fail", "title", "detail", "at": [seconds, ...]}.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edl_tools import Edit, norm

x = Edit.resume(sys.argv[1])
e = x.e
dur = float(e.get("duration", 0))
cs = sorted(e.get("cutaways", []), key=lambda c: c["start"])
caps = e.get("captions", [])
checks = []
add = lambda id, level, title, detail="", at=(): checks.append({"id": id, "level": level, "title": title, "detail": detail, "at": [round(t, 2) for t in at]})
fmt = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"

# length
add("length", "ok" if dur <= 90.05 else "fail", f"{dur:.1f} s long", "A clip runs 90 seconds or less, the hook included.")

# speaker share
cover = sum(c["end"] - c["start"] for c in cs if c["type"] != "chips")
talk = 1 - cover / dur if dur else 1
add("speaker", "ok" if 0.30 <= talk <= 0.40 else "warn", f"Speaker on camera {talk:.0%}",
    "The speaker holds 30 to 40% of the runtime; paper boards fill the rest.")

# opening
hook = e.get("hookEnd") or 3.0
early = [c for c in cs if c["start"] < hook - 0.01]
add("opening", "fail" if early else "ok", "Opens on the speaker" if not early else "A scene covers the opening",
    f"Nothing may cover the first {hook:.1f} s (the hook).", [c["start"] for c in early])

# overlaps and very short scenes
over = [(a, b) for a, b in zip(cs, cs[1:]) if a["end"] > b["start"] + 0.005]
add("overlap", "fail" if over else "ok", "Scenes overlap" if over else "No scenes overlap", "Two scenes cannot be on screen at once.", [b["start"] for a, b in over])
short = [c for c in cs if c["end"] - c["start"] < 1.0]
if short: add("short", "warn", f"{len(short)} scene(s) shorter than 1 s", "A scene needs time to be read.", [c["start"] for c in short])

# accents while he is on camera: one at least every 4 s
covered = lambda t: any(c["start"] <= t < c["end"] for c in cs if c["type"] not in ("chips", "broll", "pip"))
last, gaps = 0.0, []
for g in caps:
    if covered(g["start"]): last = g["end"]; continue
    if g["style"] != "plain": last = g["end"]; continue
    if g["start"] - last >= Edit.ACCENT_GAP: gaps.append(g["start"]); last = g["end"]
add("accents", "warn" if gaps else "ok", f"{len(gaps)} stretch(es) of 4 s with no accent" if gaps else "Accents every 2.5 to 4 s",
    "Accent the punchline word of each sentence while he is on camera.", gaps)

# Christ lines: pictures there must not show Him
spans = x.christ_spans()
imgs = [c for c in cs if c.get("src") and any(c["start"] < b and c["end"] > a for a, b in spans)]
add("christ", "warn" if imgs else "ok",
    f"{len(imgs)} drawing(s) over lines about Christ: look at each" if imgs else ("No drawings over lines about Christ" if spans else "No lines about Christ"),
    "Animation may run there, but nothing pictured may be Christ: not a figure, silhouette, shadow, hand or back view.",
    [c["start"] for c in imgs])

# lists: short items, text stays up
for c in cs:
    if c["type"] == "list":
        long_ = [it["text"] for it in c.get("items", []) if len(it["text"].split()) > 4]
        if long_: add("list-words", "warn", f"List items over four words ({len(long_)})", "Lists are for items of one to four words; set sentences as a quote.", [c["start"]])
        if c.get("items") and c["end"] - c["items"][-1]["at"] < 0.5:
            add("list-read", "warn", "A list leaves too soon", "Keep a list up at least half a second after its last item is spoken.", [c["start"]])
    if c["type"] == "quote":
        long_ = [l["text"] for l in c.get("lines", []) if l["role"] not in ("small",) and len(l["text"]) > 30]
        if long_: add("quote-len", "warn", f"Quote lines over 30 letters ({len(long_)})", "Aim for 20 to 26 letters a line.", [c["start"]])
    if c["type"] == "object":
        keys = [g for g in caps if g["style"] != "plain" and c["start"] <= g["start"] < c["end"]]
        if not keys: add("key-" + str(round(c["start"], 1)), "warn", "A drawing has no key phrase", f"Pick one to three key phrases to set above {os.path.basename(c['src'])}.", [c["start"]])

# words in order
bad = [w["start"] for g in caps for w in g["words"] if w["end"] < w["start"] - 0.001]
add("words", "fail" if bad else "ok", "Caption timing" if not bad else "Words with an end before their start", "", bad)

print(json.dumps({"duration": dur, "talking": round(talk, 3), "hookEnd": hook, "christSpans": spans, "checks": checks}))
