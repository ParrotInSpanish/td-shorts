#!/usr/bin/env python3
"""Turn a whisper word-level transcript into a DopeMotion edit decision list (edl.json).

usage: python3 -I plan.py <edit_dir> [--palette ember] [--aspect 9:16] [--max-gap 0.35]
                                       [--no-sfx] [--grain 0.22] [--handle @me]

Reads  <edit_dir>/transcript.json, <edit_dir>/probe.json, optional <edit_dir>/broll/*
Writes <edit_dir>/edl.json

The output is a solid first pass. Claude (or you) should then refine edl.json:
pick better emphasis words, write chip lists, tag labels, place b-roll by meaning.
"""
import argparse
import math
import json
import os
import re
import sys

STOP = set("""a an the and or but so of to in on at for with by from as is are was were be been being am i you he she it we
they me him her us them my your his its our their this that these those there here what which who whom whose when where why how
not no do does did doing have has had having just very really also too then than if because about into over under up down out
off again further once all any both each few more most other some such only own same can will would should could may might must
let lets let's i'm you're it's that's we're they're don't doesn't didn't can't won't isn't aren't wasn't weren't i've you've
we've they've i'll you'll we'll they'll gonna wanna like um uh yeah okay ok oh well right get got go going""".split())

POWER = set("""never always every everything nothing secret free money million billion best worst first last only fast faster
results growth viral views clients business brand insane crazy biggest simple simply easy hard mistake mistakes truth proven
guaranteed exactly instantly today now stop start must need problem solution why""".split())

NUM_WORDS = set("""zero one two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty hundred thousand
million billion percent half double triple""".split())
UNITS = set("""hours hour days day weeks week months month years year minutes minute seconds second percent % x times k m
dollars bucks views followers clients customers people sales""".split())


def clean(w: str) -> str:
    w = w.strip()
    w = re.sub(r"^[\"“”'‘(\[]+|[\"“”’)\]]+$", "", w)
    return w


def display(w: str) -> str:
    return re.sub(r"[.,!?;:…]+$", "", clean(w))


def is_number(w: str) -> bool:
    d = display(w).lower()
    return bool(re.search(r"\d", d)) or d in NUM_WORDS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit_dir")
    ap.add_argument("--palette", default="teachings", choices=["ember", "cobalt", "lime", "sepia", "mono", "crimson", "teachings"])
    ap.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1", "4:5"])
    ap.add_argument("--max-gap", type=float, default=0.35, help="pauses longer than this are cut out (seconds)")
    ap.add_argument("--no-trim", action="store_true", help="keep all pauses")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--grain", type=float, default=0.22)
    ap.add_argument("--handle", default=None)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--no-twos", action="store_true", help="animate graphics on ones instead of twos")
    ap.add_argument("--no-hud", action="store_true", help="no HUD frame on paper scenes")
    ap.add_argument("--no-scribble", action="store_true", help="no hand-drawn underline under accent words")
    ap.add_argument("--no-depth", action="store_true", help="no foreground shapes / drawn lines on paper scenes")
    ap.add_argument("--no-transitions", action="store_true", help="hard cuts only (no flash / wipe / bloom)")
    ap.add_argument("--crt", type=float, default=1.0, help="phosphor CRT look on graphics: 0 off, 1 default, 1.5 heavy")
    ap.add_argument("--anim-slow", type=float, default=1.6, help="animation speed factor: 1 = snappy, 1.6 default, 2+ = slow")
    a = ap.parse_args()

    d = a.edit_dir
    tr = json.load(open(os.path.join(d, "transcript.json")))
    probe = json.load(open(os.path.join(d, "probe.json")))
    src_dur = float(probe["duration"])

    words = []
    for seg in tr.get("segments", []):
        for w in seg.get("words", []) or []:
            t = clean(w.get("word", ""))
            if not t:
                continue
            words.append({"raw": w["word"].strip(), "text": display(w["word"]), "start": float(w["start"]), "end": float(w["end"])})
    words.sort(key=lambda w: w["start"])
    # whisper occasionally gives zero-length words: give them a little room
    for i, w in enumerate(words):
        if w["end"] - w["start"] < 0.05:
            w["end"] = w["start"] + 0.12

    # ---------- 1. silence trimming -> keep ranges in source time ----------
    if not words or a.no_trim:
        ranges = [[0.0, src_dur]]
    else:
        pre, post = 0.10, 0.20  # room around each word (times come from retime.py, so these are real margins)
        ranges = []
        for w in words:
            s, e = max(0.0, w["start"] - pre), min(src_dur, w["end"] + post)
            if ranges and s - ranges[-1][1] < a.max_gap:
                ranges[-1][1] = max(ranges[-1][1], e)
            else:
                ranges.append([s, e])

    # refs end on a deep boom with a ~1.75 s ring-out: keep up to 1.6 s of picture after the last word
    if words and not a.no_trim:
        ranges[-1][1] = min(src_dur, max(ranges[-1][1], words[-1]["end"] + 1.6))

    # every cut on a whole frame of the source, outward (the start a little earlier, the end a little later), so a
    # word's lead-in and its tail are never shaved and the footage plays exactly the audio that was planned
    F = a.fps
    snapped = []
    for k, (s, e) in enumerate(ranges):
        s = math.floor(s * F + 1e-6) / F
        e = math.ceil(e * F - 1e-6) / F
        nxt = math.floor(ranges[k + 1][0] * F + 1e-6) / F if k + 1 < len(ranges) else src_dur
        e = min(e, nxt, src_dur)
        if snapped and s <= snapped[-1][1] + 1e-6: snapped[-1][1] = e
        else: snapped.append([s, e])
    ranges = snapped

    def to_out(t):
        acc = 0.0
        for s, e in ranges:
            if t < s:
                return acc
            if t <= e:
                return acc + (t - s)
            acc += e - s
        return acc

    out_dur = sum(e - s for s, e in ranges)
    for w in words:
        w["os"], w["oe"] = to_out(w["start"]), to_out(w["end"])

    # ---------- 2. caption groups ----------
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        chars = sum(len(x["text"]) for x in cur)
        punct = bool(re.search(r"[.,!?;:…]$", w["raw"]))
        gap = (nxt["start"] - w["end"]) if nxt else 9
        if len(cur) >= 3 or punct or gap > 0.3 or chars > 16 or nxt is None:
            groups.append(cur)
            cur = []

    caps = []
    last_emph = -99.0
    cand_n = 0
    for gi, g in enumerate(groups):
        start, end = g[0]["os"], g[-1]["oe"]
        style = "plain"
        main_idx = None
        num_idx = next((k for k, w in enumerate(g) if is_number(w["raw"])), None)
        if num_idx is not None and start - last_emph > 1.5:
            style, main_idx = "stat", [num_idx]
            if num_idx + 1 < len(g) and display(g[num_idx + 1]["raw"]).lower() in UNITS:
                main_idx.append(num_idx + 1)
        else:
            best, score = None, 0
            for k, w in enumerate(g):
                t = w["text"].lower()
                if t in STOP:
                    continue
                s = len(t) + (6 if t in POWER else 0) + (2 if k == len(g) - 1 else 0)
                if s > score:
                    best, score = k, s
            strong = best is not None and score >= 8
            if gi == 0 and best is not None:
                style, main_idx = "accent", [best]
            elif strong and start - last_emph > 2.4:
                cand_n += 1
                if cand_n % 2 == 1:
                    style, main_idx = ("accent" if cand_n % 4 == 1 else "emph"), [best]
        if a.palette == "sepia" and style == "accent":
            style = "serif"
        if style != "plain":
            last_emph = start
        cw = []
        for k, w in enumerate(g):
            role = "main" if main_idx and k in main_idx else "lead"
            cw.append({"text": w["text"], "start": round(w["os"], 3), "end": round(w["oe"], 3), "role": role})
        caps.append({"start": round(start, 3), "end": round(end, 3), "style": style, "words": cw})

    # ---------- 3. segments with punch-in zoom changes ----------
    zooms = [1.0, 1.14, 1.04, 1.2]
    segments, acc, zi = [], 0.0, 0
    cap_starts_src = []  # group starts in source time, used as split points
    for g in groups:
        cap_starts_src.append(g[0]["start"] - 0.04)
    for s, e in ranges:
        cuts = [s]
        for cs in cap_starts_src:
            cs = round(cs * a.fps) / a.fps   # zoom changes on whole frames too: the voice runs on through them
            if cs > cuts[-1] + 2.2 and cs < e - 1.0:
                cuts.append(cs)
        cuts.append(e)
        for k in range(len(cuts) - 1):
            a0, a1 = cuts[k], cuts[k + 1]
            segments.append({"srcStart": round(a0, 4), "srcEnd": round(a1, 4), "outStart": round(acc, 4), "zoom": zooms[zi % len(zooms)], "focusY": 0.36})
            acc += a1 - a0
            zi += 1

    # ---------- 4. cut-aways ----------
    cutaways, busy = [], []

    def free(s, e):
        return s >= 0 and e <= out_dur - 0.8 and all(e <= b0 or s >= b1 for b0, b1 in busy)

    def snap_start(t):
        c = [g["start"] for g in caps if g["start"] >= t]
        return c[0] if c else None

    def snap_end(t):
        c = [g["end"] for g in caps if g["end"] >= t]
        return c[0] if c else t

    # lists -> chips   ("we handle editing, pacing, captions and sound design")
    sentences, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w["raw"]):
            sentences.append(cur)
            cur = []
    if cur:
        sentences.append(cur)
    for sent in sentences:
        chunks, c = [], []
        for w in sent:
            c.append(w)
            if re.search(r",$", w["raw"]):
                chunks.append(c)
                c = []
        if c:
            chunks.append(c)
        if len(chunks) < 3:
            continue
        # head = first chunk minus its last 1-3 words (the first item); items = rest
        first = chunks[0]
        lens = sorted(len([x for x in ch if x["text"].lower() not in ("and", "or", "plus", "also")]) for ch in chunks[1:])
        n_item = max(1, min(len(first) - 1, lens[len(lens) // 2]))
        head, items_w = first[:-n_item], [first[-n_item:]] + chunks[1:]
        items = []
        for it in items_w:
            ws = [x for x in it if x["text"].lower() not in ("and", "or", "plus", "also")]
            if not ws or len(ws) > 3:
                items = []
                break
            items.append({"text": " ".join(x["text"] for x in ws).capitalize(), "at": round(ws[0]["os"], 3)})
        if len(items) < 3:
            continue
        title_ws = [x["text"] for x in head if x["text"].lower() not in ("so", "and", "but", "um", "uh")][-3:]
        title = " ".join(title_ws) or "WE HANDLE"
        s0 = round((head[0]["os"] if head else items[0]["at"]) - 0.05, 3)
        sent_end = sent[-1]["oe"] + 0.35
        nxt = [g["start"] for g in caps if g["start"] > sent[-1]["os"] + 0.01]
        e0 = round(min(max(sent_end, items[-1]["at"] + 0.9), nxt[0] if nxt else out_dur), 3)
        if free(s0, e0):
            n_lists = sum(1 for c in cutaways if c["type"] in ("chips", "list"))
            if n_lists % 2 == 0 and all(len(i["text"].split()) <= 2 for i in items):
                # pin P1: italic serif bullet list on paper (alternates with chips)
                cutaways.append({"type": "list", "start": s0, "end": e0, "title": title.capitalize(), "items": items})
            else:
                cutaways.append({"type": "chips", "start": s0, "end": e0, "title": title, "items": items})
            busy.append((s0, e0))

    # card-deck on paper every ~11s
    t = 3.5
    while t < out_dur - 4:
        s0 = snap_start(t)
        if s0 is None:
            break
        e0 = snap_end(s0 + 2.8)
        if e0 - s0 > 4.2:
            e0 = s0 + 3.6
        if free(s0, e0) and e0 - s0 >= 1.8:
            cutaways.append({"type": "cards", "start": round(s0, 3), "end": round(e0, 3), "label": "words"})
            busy.append((s0, e0))
            t = e0 + 9.0
        else:
            t += 1.0

    # b-roll if the user supplied any
    bdir = os.path.join(d, "broll")
    media = sorted(f for f in os.listdir(bdir) if not f.startswith(".")) if os.path.isdir(bdir) else []
    if media:
        n = len(media)
        for k, f in enumerate(media):
            target = out_dur * (k + 0.6) / (n + 0.4)
            for shift in [0, 1.5, -1.5, 3, -3, 4.5, -4.5]:
                s0 = snap_start(max(1.0, target + shift))
                if s0 is None:
                    continue
                e0 = min(s0 + 2.2, out_dur - 1)
                if free(s0, e0):
                    cutaways.append({"type": "broll", "start": round(s0, 3), "end": round(e0, 3), "src": f"broll/{f}"})
                    busy.append((s0, e0))
                    break

    cutaways.sort(key=lambda c: c["start"])

    # pins P2/P3/P4: transitions into paper scenes rotate flash -> wipe -> bloom; decorations rotate too
    if not a.no_transitions:
        cycle = ["flash", "wipe", "bloom"]
        k = 0
        for c in cutaways:
            if c["type"] in ("cards", "list", "statcard", "bubbles", "banner", "object"):
                c["transIn"] = cycle[k % 3]
                c["transOut"] = "bloom" if cycle[k % 3] == "bloom" else "cut"
                k += 1
    decos = {"list": ["blob", "pulse"], "statcard": ["pulse", "line"]}
    for i, c in enumerate(cutaways):
        if c["type"] in decos:
            c["deco"] = decos[c["type"]][i % 2]

    W, H = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}[a.aspect]
    edl = {
        "version": 1,
        "video": "video.mp4",
        "fps": a.fps,
        "width": W,
        "height": H,
        "duration": round(out_dur, 3),
        "src": {"width": probe["width"], "height": probe["height"], "duration": src_dur},
        "palette": a.palette,
        "grain": a.grain,
        "animSlow": a.anim_slow,
        "hud": not a.no_hud,
        "scribble": not a.no_scribble,
        "depthShapes": not a.no_depth,
        "onTwos": not a.no_twos,
        "crt": a.crt,
        "sfx": not a.no_sfx,
        "handle": a.handle,
        "segments": segments,
        "captions": caps,
        "cutaways": cutaways,
    }
    json.dump(edl, open(os.path.join(d, "edl.json"), "w"), indent=1)
    kinds = {}
    for c in cutaways:
        kinds[c["type"]] = kinds.get(c["type"], 0) + 1
    print(f"edl: {src_dur:.1f}s source -> {out_dur:.1f}s edit | {len(segments)} shots | {len(caps)} caption groups "
          f"({sum(1 for c in caps if c['style'] != 'plain')} emphasis) | cutaways {kinds}")


if __name__ == "__main__":
    sys.exit(main())
