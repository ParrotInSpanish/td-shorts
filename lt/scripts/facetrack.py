#!/usr/bin/env python3
"""Face track for vertical edits from wide footage.

  facetrack.py <edit-dir> [--step 0.25] [--smooth 0.4]

Samples <edit-dir>/video.mp4 every `step` seconds, finds the main face (Apple Vision), fills gaps, smooths, and writes edl.faceTrack = {step, x[], y[]}
(face centre as source fractions). Footage.tsx then cover-crops around the face.
"""
import json, os, sys, argparse
import numpy as np
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("--step", type=float, default=0.25)
ap.add_argument("--smooth", type=float, default=0.4, help="gaussian sigma in seconds (1.0 lagged behind a speaker leaning to read)")
a = ap.parse_args()

# Apple Vision face detector (scripts/faces.swift, compiled to scripts/faces)
here = os.path.dirname(os.path.abspath(__file__))
binp = os.path.join(here, "faces")
if not os.path.exists(binp) or os.path.getmtime(binp) < os.path.getmtime(binp + ".swift"):
    subprocess.run(["swiftc", "-O", binp + ".swift", "-o", binp], check=True, capture_output=True)
out = subprocess.run([binp, os.path.join(a.dir, "video.mp4"), str(a.step)], check=True, capture_output=True, text=True).stdout
rows = [l.split() for l in out.strip().splitlines()]

steps = len(rows)
xs = np.array([float(r[1]) for r in rows]); ys = np.array([float(r[2]) for r in rows])
# reject stray hits far from the running median
ok = ~np.isnan(xs)
if ok.any():
    mx = np.nanmedian(xs)
    xs[np.abs(xs - mx) > 0.35] = np.nan; ys[np.isnan(xs)] = np.nan
found = int(np.sum(~np.isnan(xs)))
if found == 0:
    print("facetrack: no faces found; leaving edl untouched"); sys.exit(0)
idx = np.arange(steps); m = ~np.isnan(xs)
xs = np.interp(idx, idx[m], xs[m]); ys = np.interp(idx, idx[m], ys[m])
# median kills single-sample spikes, gaussian makes it glide like a camera operator
def med(v, r=2):
    return np.array([np.median(v[max(0, i - r): i + r + 1]) for i in range(len(v))])
xs, ys = med(xs), med(ys)
sig = max(1e-3, a.smooth / a.step); rad = int(sig * 3)
ker = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2); ker /= ker.sum()
pad = lambda v: np.concatenate([np.full(rad, v[0]), v, np.full(rad, v[-1])])
xs = np.convolve(pad(xs), ker, "valid"); ys = np.convolve(pad(ys), ker, "valid")

p = os.path.join(a.dir, "edl.json")
e = json.load(open(p))
e["faceTrack"] = {"step": a.step, "x": [round(float(v), 4) for v in xs], "y": [round(float(v), 4) for v in ys]}
json.dump(e, open(p, "w"), indent=1)
print(f"facetrack: {found}/{steps} samples with a face, x {xs.min():.2f}-{xs.max():.2f}, y {ys.min():.2f}-{ys.max():.2f}")
