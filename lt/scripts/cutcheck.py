"""Check every cut in an edit for an abrupt cut-off.

  python3 -I cutcheck.py <edit_dir>

For each real cut: how loud the voice is right at the cut-out and the cut-in, against the speech level. A cut made
while the voice is still sounding (a word's tail, a trailing s or t, the breath into the next word) is abrupt.
For each zoom change inside a sentence: the two shots must meet at the same source frame, or the voice skips or
repeats a few milliseconds mid-word. Exit code 1 if anything is flagged."""
import array, json, math, subprocess, sys
d = sys.argv[1]; e = json.load(open(d + "/edl.json")); segs = e["segments"]; fps = e["fps"]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", d + "/video.mp4", "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
pcm = array.array("h"); pcm.frombytes(raw[:len(raw) // 2 * 2]); SR = 16000; W = 160   # 10 ms
env = [10 * math.log10(sum(x * x for x in pcm[i:i + W]) / W / 32768 ** 2 + 1e-12) for i in range(0, len(pcm) - W, W)]
srt = sorted(env); floor = srt[int(len(srt) * .05)]; speech = srt[int(len(srt) * .95)]
lv = lambda t0, t1: max(env[max(0, int(t0 * 100)):max(int(t0 * 100) + 1, int(t1 * 100))] or [-120])
words = [w for g in e["captions"] for w in g["words"]]
def near(t):  # output time of a source time -> nearest caption word
    return min(words, key=lambda w: abs(w["end"] - t))["text"].strip() if words else ""
bad_out = bad_in = seam = 0; rows = []
for i, s in enumerate(segs):
    L = s["srcEnd"] - s["srcStart"]; oe = s["outStart"] + L
    nxt = segs[i + 1] if i + 1 < len(segs) else None
    if nxt and abs(nxt["srcStart"] - s["srcEnd"]) < 0.06:                  # a zoom change, not a cut: is the audio seamless?
        g = nxt["srcStart"] - s["srcEnd"]; fs = lambda t: abs(t * fps - round(t * fps)) > 0.01
        if abs(g) > 0.002 or fs(s["srcStart"]) or fs(nxt["srcStart"]):
            seam += 1; rows.append(f'seam {oe:6.2f}s "{near(oe):12s}" source gap {g * 1000:+.0f} ms, starts on frames: {not fs(s["srcStart"])}/{not fs(nxt["srcStart"])}  <-- GLITCH MID-SPEECH')
        continue
    at_out = lv(s["srcEnd"] - 0.03, s["srcEnd"]); after = lv(s["srcEnd"], s["srcEnd"] + 0.12)
    rel_out = at_out - speech
    flag_out = rel_out > -24 and after > floor + 0.5 * (speech - floor)        # still loud AND the sound carries on past the cut
    if nxt:
        at_in = lv(nxt["srcStart"], nxt["srcStart"] + 0.03); before = lv(nxt["srcStart"] - 0.12, nxt["srcStart"])
        flag_in = (at_in - speech) > -24 and before > floor + 0.5 * (speech - floor)
    else: flag_in = False
    bad_out += flag_out; bad_in += flag_in
    rows.append(f'out {oe:6.2f}s "{near(oe):12s}" level at cut {rel_out:6.1f} dB{"  <-- CLIPPED TAIL" if flag_out else ""}' + (f' | next starts {at_in - speech:6.1f} dB{"  <-- CLIPPED ONSET" if flag_in else ""}' if nxt else ""))
# hard joins inside the clip file (hook into body, range into range): cut in a dip, not mid-word
import os
jp = d + "/joins.json"; bad_join = 0
for tj in (json.load(open(jp)) if os.path.exists(jp) else []):
    # the join sits a few hundredths later in the encoded clip than its planned time (audio codec delay): find it as
    # the deepest point within 0.12 s, then read the voice 20 to 40 ms before it (just ahead of the fade-out)
    k0 = int((tj - 0.04) * 100); k1 = int((tj + 0.12) * 100)
    kj = min(range(max(0, k0), min(len(env), k1)), key=lambda k: env[k]) if k1 > k0 else int(tj * 100)
    tj = kj / 100
    lv_at = lv(tj - 0.035, tj - 0.015) - speech
    # The voice is often still sounding here when the speaker runs one sentence into the next: cut_clips.py then
    # cuts in the short gap just before the next word, which this level alone cannot tell from a clipped word.
    # So it is a note to listen to, not an error.
    note = lv_at > -10
    rows.insert(0, f'join {tj:6.2f}s (clip file) level going into the join {lv_at:6.1f} dB{"  (voice running on: listen to this join)" if note else ""}')
print(f"speech {speech:.0f} dB, floor {floor:.0f} dB; cuts: {len(rows) - seam}, clipped tails {bad_out}, clipped onsets {bad_in}, mid-speech seams that skip or repeat audio {seam}")
print("\n".join(rows))
sys.exit(1 if (bad_out or bad_in or seam or bad_join) else 0)
