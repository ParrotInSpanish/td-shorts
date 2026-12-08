#!/usr/bin/env python3
"""Re-time whisper's words onto the real speech in the audio.

  python3 -I retime.py <edit_dir>

Whisper's word times drift by up to ~0.4 s around pauses (a word start placed inside the silence before it, a word
stretched across a pause). That clips word endings at the silence-trim cuts and fires captions and clicks off the
beat. This measures the silences in <edit_dir>/video.mp4 (ffmpeg silencedetect), splits the word sequence across the
speech islands between them (dynamic programming on speaking rate + whisper's rough position), and rewrites
<edit_dir>/transcript.json. The untouched whisper output is kept once as transcript.whisper.json and is always the
input, so the step is re-runnable.
"""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_env import Env


def refine_edges(ws, wav):
    """Time each word's START and END on the sound itself, not only on the pauses between islands: a word's end
    moves forward to where its voice has decayed (a trailing s, t or breath) and back out of a pause whisper put it
    in; its start moves back to where its sound begins. Without this the cut after a word fell on its tail (an
    abrupt cut-off) and the cut before a word clipped its first consonant. Each edge stays between its neighbours."""
    ev = Env(wav); moved = 0
    for i, w in enumerate(ws):
        nxt = ws[i + 1]["start"] if i + 1 < len(ws) else ev.t0 + len(ev.db) * 0.01
        e = ev.sound_end(w["end"], limit=min(nxt - 0.01, w["end"] + 0.6))
        e = max(e, w["start"] + 0.06)
        if abs(e - w["end"]) > 0.02: moved += 1
        w["end"] = round(e, 3)
    for i, w in enumerate(ws):
        prv = ws[i - 1]["end"] if i else 0.0
        st = ev.sound_start(w["start"], limit=max(prv + 0.01, w["start"] - 0.4))
        st = min(st, w["end"] - 0.06)
        if abs(st - w["start"]) > 0.02: moved += 1
        w["start"] = round(st, 3)
    print(f"retime: word edges timed on the sound ({moved} start/end moved by more than 20 ms; quiet level {ev.quiet:.0f} dB)")
    return ws


def write(t, ws, dst):
    t["segments"] = [{"id": 0, "start": ws[0]["start"], "end": ws[-1]["end"], "text": t["text"], "words": ws}]
    json.dump(t, open(dst, "w"), indent=1)

d = sys.argv[1]
dst = os.path.join(d, "transcript.json"); src = os.path.join(d, "transcript.whisper.json"); wav = os.path.join(d, "video.mp4")
if not os.path.exists(src): shutil.copy(dst, src)
t = json.load(open(src)); ws = [dict(w) for s in t["segments"] for w in s["words"]]
dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav],capture_output=True,text=True).stdout)
# Where is the silence threshold for THIS recording? A studio take is silent below -38 dB. An outdoor take (wind,
# water: LT2633, shot by the lake) never gets that quiet, so a fixed -38 dB found no pauses for 12 s at a time and
# the words were spread evenly over them, up to 1.5 s off. Measure the loudness envelope: a studio floor sits near
# -72 dB and keeps the old -38 dB peak detector unchanged; a floor above -62 dB is a noisy take, and its pauses are
# read off the envelope with the threshold 45% of the way from the noise floor up to the speech level.
import array, math
raw = subprocess.run(["ffmpeg","-v","error","-i",wav,"-vn","-ac","1","-ar","8000","-f","s16le","-"],capture_output=True).stdout
pcm = array.array("h"); pcm.frombytes(raw[:len(raw) // 2 * 2]); WIN = 160; FR = WIN / 8000.0   # 20 ms frames
env = [10 * math.log10(sum(x * x for x in pcm[i:i + WIN]) / WIN / 32768.0 ** 2 + 1e-12) for i in range(0, len(pcm) - WIN + 1, WIN)]
srt = sorted(env); floor = srt[int(len(srt) * 0.05)]; speech = srt[int(len(srt) * 0.95)]
thr = floor + 0.45 * (speech - floor)
if floor <= -62 or len(env) < 50:
    log = subprocess.run(["ffmpeg","-hide_banner","-i",wav,"-vn","-ac","1","-ar","16000","-af","silencedetect=noise=-38dB:d=0.15","-f","null","-"],capture_output=True,text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([-0-9.]+)", log)]; se = [float(x) for x in re.findall(r"silence_end: ([-0-9.]+)", log)]
    if len(se) < len(ss): se.append(dur)
else:
    print(f"retime: noisy recording (floor {floor:.0f} dB, speech {speech:.0f} dB): silence threshold {thr:.0f} dB on the loudness envelope")
    med = [sorted(env[max(0, i - 2):i + 3])[len(env[max(0, i - 2):i + 3]) // 2] for i in range(len(env))]   # a lone click does not end a pause
    ss, se, run = [], [], None
    for i, v in enumerate(med + [0.0]):
        if v < thr and run is None: run = i
        elif v >= thr and run is not None:
            if (i - run) * FR >= 0.15: ss.append(run * FR); se.append(min(dur, i * FR))
            run = None
    # a blip of noise inside a pause is not a word: close any gap between two silences that is under 0.2 s
    k = 1
    while k < len(ss):
        if ss[k] - se[k - 1] < 0.2: se[k - 1] = se[k]; del ss[k], se[k]
        else: k += 1
isl, p = [], 0.0
for a, b in zip(ss, se):
    if a - p > 0.08: isl.append([max(0, p), a])
    p = b
if dur - p > 0.08: isl.append([p, dur])
# A hard cut (the end of the hook, a join between two ranges) has no pause, so the speech on both sides reads as ONE
# island and its words get spread evenly across the cut: captions drifted up to 0.9 s late through a hook
# (LT2633 clip 1). Split the island at every join that cut_clips.py recorded.
jp = os.path.join(d, "joins.json"); hp = os.path.join(d, "hook.json")
joins = json.load(open(jp)) if os.path.exists(jp) else ([json.load(open(hp)).get("hookEnd")] if os.path.exists(hp) else [])
nsplit = 0
for tj in sorted(x for x in joins if x):
    for k, (a, b) in enumerate(isl):
        if a + 0.12 < tj < b - 0.12: isl[k:k + 1] = [[a, tj - 0.01], [tj + 0.01, b]]; nsplit += 1; break
if nsplit: print(f"retime: {nsplit} island(s) split at hard cuts")
n, K = len(ws), len(isl)
if K < max(2, n / 60):   # too few measurable pauses (noisy audio, music under the voice): keep whisper's times
    print(f"retime: only {K} speech island(s) for {n} words, keeping whisper's word times")
    write(t, refine_edges(ws, wav), dst); sys.exit(0)
ch = [max(1, len(re.sub(r"[^A-Za-z0-9]", "", w["word"]))) + 1 for w in ws]
pre = [0]
for c in ch: pre.append(pre[-1] + c)
rate = sum(b - a for a, b in isl) / pre[-1]
cutpts = [x for x in joins if x]
def dist(w, k):
    m = (w["start"] + w["end"]) / 2; a, b = isl[k]
    c = 0 if a <= m <= b else min(abs(m - a), abs(m - b))
    # no word is spoken across a hard cut: a word whisper heard clearly on one side stays on that side (without this
    # the speaking-rate term moved "late." out of a fast-spoken hook into the sentence after the cut)
    for tj in cutpts:
        if abs(m - tj) > 0.15 and (m < tj) != ((a + b) / 2 < tj): c += 3.0
    return c
dpre = [[0] * (n + 1) for _ in range(K)]
for k in range(K):
    for i in range(n): dpre[k][i + 1] = dpre[k][i] + dist(ws[i], k) ** 2
INF = 1e18
best = [[INF] * (n + 1) for _ in range(K + 1)]; back = [[0] * (n + 1) for _ in range(K + 1)]
best[0][0] = 0
for k in range(K):
    d = isl[k][1] - isl[k][0]
    for i in range(n + 1):
        if best[k][i] >= INF: continue
        for j in range(i, min(n, i + 60) + 1):
            if j == i: c = 50 * d * d + (0 if d < 0.3 else 100)
            else: c = (d - rate * (pre[j] - pre[i])) ** 2 / max(d, 0.3) + 2.0 * (dpre[k][j] - dpre[k][i])
            if best[k][i] + c < best[k + 1][j]: best[k + 1][j] = best[k][i] + c; back[k + 1][j] = i
j = n; cuts = []
for k in range(K, 0, -1): i = back[k][j]; cuts.append((k - 1, i, j)); j = i
for k, i, j in reversed(cuts):
    if j == i: continue
    a, b = isl[k]; tot = pre[j] - pre[i]
    bounds = [a + (b - a) * (pre[x] - pre[i]) / tot for x in range(i, j + 1)]
    for x in range(i + 1, j):          # keep whisper's inner boundary when it is plausible
        wb = ws[x]["start"]
        # Inside one island whisper's own boundary beats an even spread by letter count: the spread ignores short
        # pauses that went unmeasured and gives "11" the time of two letters. Only the island's two ends are snapped.
        if a + 0.05 < wb < b - 0.05: bounds[x - i] = wb
    for x in range(1, len(bounds)): bounds[x] = max(bounds[x], bounds[x - 1] + 0.05)
    bounds[-1] = max(bounds[-1], b)
    for x in range(i, j): ws[x]["start"], ws[x]["end"] = round(bounds[x - i], 3), round(bounds[x - i + 1], 3)
print(f"retime: {n} words onto {K} speech islands")
write(t, refine_edges(ws, wav), dst)
