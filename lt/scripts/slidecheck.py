"""Where the footage is not clean speaker (slides, their fades, stock photos) and no cut-away covers it, in edit time."""
import json, subprocess, sys, numpy as np
d = sys.argv[1]; e = json.load(open(f"{d}/edl.json"))
W, H, FPS = 64, 36, 20
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{d}/video.mp4", "-vf", f"fps={FPS},scale={W}:{H},format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(float)
top = fr[:, :9, :].mean(axis=(1, 2))           # stone hillside behind him: bright; slides: dark
ref = np.median(top[top > np.percentile(top, 60)])
clean = top >= 0.88 * ref
def src_at(t):  # edit time -> clip time
    for s in e["segments"]:
        L = s["srcEnd"] - s["srcStart"]
        if s["outStart"] <= t < s["outStart"] + L: return s["srcStart"] + t - s["outStart"]
    return None
cov = [(c["start"], c["end"]) for c in e["cutaways"]]
bad = []; t = 0.0
while t < e["duration"]:
    s = src_at(t)
    if s is not None and not any(a <= t < b for a, b in cov):
        i = min(int(s * FPS), len(clean) - 1)
        if not clean[i]: bad.append(round(t, 2))
    t += 0.05
# group
runs = []
for t in bad:
    if runs and t - runs[-1][1] <= 0.11: runs[-1][1] = t
    else: runs.append([t, t])
print(d.split("/")[-1], "ref", round(ref), "uncovered non-speaker:", [(a, round(b + 0.05, 2)) for a, b in runs] or "none")
