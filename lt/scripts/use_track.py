#!/usr/bin/env python3
"""Use a supplied music track as the bed of an edit (instead of generating one).

  python3 -I use_track.py <edit_dir> <track.mp3|wav> [--start 0]

Takes the track from --start for the length of the edit (+1.5 s), narrows its loudness range so quiet openings stay
audible and swells do not bury the voice, sets it to the same -20 LUFS the generated beds have, fades it in and out,
and writes <edit_dir>/audio/music.wav + music.json. Render with --music-db -8 (the house level under the voice).
"""
import argparse, json, os, re, subprocess
ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("track"); ap.add_argument("--start", type=float, default=0.0)
a = ap.parse_args()
e = json.load(open(os.path.join(a.dir, "edl.json"))); dur = round(e["duration"] + 1.5, 2)
out = os.path.join(a.dir, "audio", "music.wav"); os.makedirs(os.path.dirname(out), exist_ok=True); tmp = out + ".tmp.wav"
def lufs(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)[-1])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.start), "-i", a.track, "-t", str(dur), "-vn", "-af", "loudnorm=I=-22:LRA=11:TP=-2",
                "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", tmp], check=True)
gain = -20.0 - lufs(tmp)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={gain:.2f}dB,afade=t=in:d=0.3,afade=t=out:st={dur - 3:.2f}:d=3",
                "-c:a", "pcm_s24le", out], check=True); os.remove(tmp)
json.dump({"source": f"user track: {os.path.basename(a.track)} (from {a.start:.1f}s for {dur:.1f}s, loudness range narrowed, -20 LUFS)",
           "seconds": dur, "prompt": None, "bpm": None, "seed": None}, open(os.path.join(a.dir, "audio", "music.json"), "w"), indent=1)
print(f"music: {os.path.basename(a.track)} -> {dur:.1f}s at {lufs(out):.1f} LUFS")
