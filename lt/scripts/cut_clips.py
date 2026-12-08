#!/usr/bin/env python3
"""Cut the approved clips out of the source, each from one or more ranges, snapped to clean word boundaries.

  python3 -I cut_clips.py <video> <words.json> <clips.json> <out_dir>

clips.json: [{"name": "01-short-title", "hook": [start, end], "ranges": [[start, end], ...]}]  (source seconds)
"hook" (optional): a short provocative line (3-8 s) cut to the very front as a cold open, then a hard cut to the
clip from its first range. The hook may also appear again in its place in the
body (it lands harder the second time) or be removed from the body: drop it from "ranges" if you don't want it twice.
Every range start moves back to just before its first word, every end forward to just after its last word,
so no clip starts or ends mid-word. Ranges are joined with hard cuts. Each clip must be 90 s or less.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_env import Env

video, words_p, clips_p, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)
words = json.load(open(words_p)); clips = json.load(open(clips_p))


FADE = 0.025  # seconds faded out and in where two ranges meet: a join in running speech glides instead of snapping


def snap(a, b):
    """A range's edges on the SOUND of its first and last word: the start goes back to where the first word's sound
    begins (a breath, a p or t burst) and the end forward to where the last word has decayed (a trailing s or t),
    plus a little room, without reaching the neighbouring words. Whisper's word times alone shaved those edges, and a
    join (hook into body, range into range) then cut a word off abruptly.
    Where the speech runs on with no pause, the cut goes in the quietest moment just before the next word starts:
    the long-form transcript ends words early (it ended "religion" 170 ms before the word did), but its next-word
    starts are close, and the gap between two words sits right before the next one."""
    inside = [w for w in words if w["end"] > a + 0.05 and w["start"] < b - 0.05]
    if not inside: return a, b
    first, last = inside[0], inside[-1]
    prv = [w for w in words if w["end"] <= first["start"]]; nxt = [w for w in words if w["start"] >= last["end"]]
    lo = prv[-1]["end"] + 0.03 if prv else 0.0
    hi = nxt[0]["start"] - 0.03 if nxt else last["end"] + 1.0
    ev = Env(video, start=max(0.0, first["start"] - 8.0), end=first["start"] + 8.0)
    if prv and first["start"] - prv[-1]["end"] < 0.12:
        # no pause before the first word (a hook lifted out of a sentence): cut in the dip between the two words
        s = ev.quietest(first["start"] - 0.15, first["start"] + 0.06); lo = min(lo, s)
    else:
        lim = max(lo, first["start"] - 0.4)
        ss = ev.sound_start(first["start"], limit=lim)
        if prv and ss <= lim + 0.005:
            s = ev.quietest(first["start"] - 0.15, first["start"] + 0.06); lo = min(lo, s)
        else:
            s = min(first["start"] - 0.12, ss - 0.06)
    ev = Env(video, start=max(0.0, last["end"] - 8.0), end=last["end"] + 8.0)
    if nxt and nxt[0]["start"] - last["end"] < 0.12:
        # the last word runs straight into the next one: whisper's boundary sits mid-sound, so cut in the real dip
        # between them (a few hundredths later or earlier), where the voice is quietest
        e = ev.quietest(nxt[0]["start"] - 0.12, nxt[0]["start"] + 0.12); hi = max(hi, e)
    else:
        lim = min(hi, last["end"] + 0.6)
        se = ev.sound_end(last["end"], limit=lim)
        if nxt and se >= lim - 0.005:
            # the voice never fell quiet before the next word (a breath-length gap, the sentence running on): cut in
            # the quietest moment between the two words instead of on the next word's doorstep
            e = ev.quietest(nxt[0]["start"] - 0.12, nxt[0]["start"] + 0.12); hi = max(hi, e)
        else:
            e = max(last["end"] + 0.15, se + 0.10)
    return round(max(lo, s, 0.0), 3), round(min(hi, e), 3)


for c in clips:
    rs = [snap(a, b) for a, b in c["ranges"]]
    if c.get("hook"):
        rs = [snap(*c["hook"])] + rs
    total = sum(b - a for a, b in rs)
    assert total <= 90.5, f"{c['name']} is {total:.1f}s (max 90)"
    args, fl = [], ""
    for i, (a, b) in enumerate(rs):
        args += ["-ss", str(a), "-to", str(b), "-i", video]
        # a short fade where two ranges meet (FADE): no click, and a join in running speech glides
        fl = f"[{i}:a]afade=t=in:d={FADE},afade=t=out:st={max(0.0, b - a - FADE):.3f}:d={FADE}[a{i}];" + fl + f"[{i}:v][a{i}]"
    dst = os.path.join(out, c["name"] + ".mp4")
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
    if len(rs) == 1:
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, *enc, dst], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", fl + f"concat=n={len(rs)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", *enc, dst], check=True)
    if c.get("hook"):
        json.dump({"hookEnd": round(rs[0][1] - rs[0][0], 2)}, open(os.path.join(out, c["name"] + ".hook.json"), "w"))
    # where the ranges meet, in clip seconds: retime.py splits the speech there (a hard cut has no pause to measure)
    joins, acc = [], 0.0
    for a, b in rs[:-1]: acc += b - a; joins.append(round(acc, 2))
    json.dump(joins, open(os.path.join(out, c["name"] + ".joins.json"), "w"))
    print(f"{c['name']}: {total:.1f}s from {len(rs)} range(s){' (hook first)' if c.get('hook') else ''} -> {dst}")
