#!/usr/bin/env python3
"""Transcribe a long source video with word timestamps, fast (4 parallel whisper chunks).

  python3 -I transcribe.py <video> <out_dir> [--model small] [--chunks 4]

Writes <out_dir>/words.json ([{text, start, end}] in source seconds), <out_dir>/transcript.txt
("[mm:ss.s] sentence" per segment, for reading and picking clips) and <out_dir>/audio.wav.
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("out")
ap.add_argument("--model", default="small"); ap.add_argument("--chunks", type=int, default=4)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
wav = os.path.join(a.out, "audio.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", wav], check=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True).stdout)
step = dur / a.chunks + 1


def run(i):
    d = os.path.join(a.out, f"chunk{i}"); os.makedirs(d, exist_ok=True)
    c = os.path.join(d, "c.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(i * (dur / a.chunks)), "-t", str(step), "-i", wav, c], check=True)
    subprocess.run(["whisper", c, "--model", a.model, "--language", "en", "--fp16", "False", "--threads", "2",
                    "--word_timestamps", "True", "--output_format", "json", "--output_dir", d], check=True, capture_output=True)
    return i, json.load(open(os.path.join(d, "c.json")))


words, lines = [], []
with ThreadPoolExecutor(a.chunks) as ex:
    for i, j in sorted(ex.map(run, range(a.chunks))):
        off = i * (dur / a.chunks); lim = (i + 1) * (dur / a.chunks)
        for s in j["segments"]:
            if s["start"] + off >= lim or (words and s["start"] + off < words[-1]["end"] - 0.05): continue  # overlap guard
            lines.append(f"[{int((s['start'] + off) // 60):02d}:{(s['start'] + off) % 60:04.1f}] {s['text'].strip()}")
            for w in s.get("words", []):
                words.append({"text": w["word"].strip(), "start": round(w["start"] + off, 2), "end": round(w["end"] + off, 2)})
json.dump(words, open(os.path.join(a.out, "words.json"), "w"))
open(os.path.join(a.out, "transcript.txt"), "w").write("\n".join(lines) + "\n")
print(f"transcribed {dur / 60:.1f} min: {len(words)} words -> {a.out}/transcript.txt")
