#!/usr/bin/env python3
"""Generate a music bed for a DopeMotion edit with Audio Studio MCP (Stable Audio 3, local).

Run with Audio Studio's own Python (it has the `mcp` client):
  ~/mcp-servers/audio-studio-mcp/.venv/bin/python music.py <edit_dir> [--prompt "..."] [--bpm 92] [--seed N] [--force]

Writes <edit_dir>/audio/music.wav (48 kHz, -20 LUFS, faded) and music.json (prompt, seed, source).
Cached: skipped when music.json already matches the prompt, bpm and seed (use --force to re-roll).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SERVER = Path(os.environ.get("AUDIO_STUDIO_DIR", Path.home() / "mcp-servers" / "audio-studio-mcp"))

# Beds that sit UNDER a voice: no lead melody, no vocals, steady, mid-light energy. Never hip hop / trap / boom bap.
NEGATIVE = "hip hop, lo-fi hip hop, trap, phonk, rap, boom bap drums, 808 trap hats, vocals, singing"
# Measured on the 12 reference reels (references/sound-analysis.md): one continuous, confident and cool
# tech-house / corporate-house instrumental at 112-124 BPM (median 117), punchy kick, rolling sub, quiet under the voice.
PALETTE_MUSIC = {
    "ember": ("Confident cool tech house instrumental, punchy kick, rolling sub bass, crisp hi-hats, short muted synth "
              "plucks, minimal and groovy, steady energy, no vocals, no lead melody", 118),
    "cobalt": ("Clean corporate house instrumental for a tech product video, tight kick, warm sub bass, airy pads, soft "
               "plucked arpeggio, optimistic and focused, no vocals", 120),
    "lime": ("Funky disco house instrumental, bouncy bassline, four-on-the-floor kick, crisp claps, playful plucks, "
             "fresh and upbeat, no vocals", 118),
    "sepia": ("Warm deep house instrumental, soft Rhodes keys, rounded sub bass, gentle shuffled hats, intimate and "
              "relaxed podcast mood, no vocals", 112),
    "teachings": ("Classical chamber music in a minor key, baroque inspired: flowing string quartet with a steady moving "
                  "cello line and gentle violin and viola figures, soft piano arpeggios, moderate walking tempo with "
                  "forward motion, thoughtful, dignified and reverent, no percussion, no vocals", 96),
    "crimson": ("Dark serious minimal tech house instrumental, deep pulsing sub bass, tight kick, sparse metallic "
                "percussion, restrained tension for a political news edit, no vocals, no lead melody", 116),
    "mono": ("Dark minimal techno instrumental, tight kick, pulsing sub bass, sparse metallic percussion, focused "
             "documentary tension, no vocals", 122),
}


def text_of(r) -> str:
    return "".join(getattr(c, "text", "") for c in r.content)


async def call(c: Client, name: str, args: dict) -> dict:
    r = await c.call_tool(name, args)
    t = text_of(r)
    if r.is_error:
        sys.exit(f"audio-studio {name} failed: {t}")
    return json.loads(t)


async def run(a) -> None:
    d = Path(a.edit_dir)
    edl = json.loads((d / "edl.json").read_text())
    default_prompt, default_bpm = PALETTE_MUSIC.get(edl.get("palette", "ember"), PALETTE_MUSIC["ember"])
    prompt = a.prompt or default_prompt
    bpm = a.bpm or default_bpm
    seconds = round(min(float(edl["duration"]) + 1.5, 380.0), 2)
    out_dir = d / "audio"
    out_dir.mkdir(exist_ok=True)
    meta_p = out_dir / "music.json"
    want = {"prompt": prompt, "bpm": bpm, "seed": a.seed, "negative": NEGATIVE}
    if not a.force and meta_p.is_file() and (out_dir / "music.wav").is_file():
        old = json.loads(meta_p.read_text())
        if all(old.get(k) == v for k, v in want.items() if v is not None) and old.get("seconds", 0) >= seconds - 0.05:
            print(f"music cached: {out_dir / 'music.wav'}")
            return

    work = out_dir / "_studio"
    work.mkdir(exist_ok=True)
    params = StdioServerParameters(command=str(SERVER / ".venv" / "bin" / "audio-studio-mcp"), args=[],
                                   env={**os.environ, "AUDIO_STUDIO_OUTPUT_DIR": str(work)})
    async with Client(params, read_timeout_seconds=1200) as c:
        gen_args = {"prompt": prompt, "audio_type": "music", "duration_seconds": seconds, "bpm": bpm,
                    "variations": 1, "negative_prompt": NEGATIVE, "cfg": 3.0, "title": "dopemotion_bed", "original_idea": "music bed for a DopeMotion edit"}
        if a.seed is not None:
            gen_args["seed"] = a.seed
        g = await call(c, "generate_audio", gen_args)
        cand = g["candidates"][0]
        p = await call(c, "process_audio", {
            "input_audio": cand["path"], "normalize": "loudness", "target_lufs": -20, "peak_ceiling_db": -1,
            "fade_in_ms": 250, "fade_out_ms": 1500, "sample_rate": 48000, "format": "wav", "title": "music_proc"})
        await call(c, "unload_models", {})
    shutil.move(p["path"], out_dir / "music.wav")
    meta_p.write_text(json.dumps({**want, "seed": cand["seed"], "seconds": seconds,
                                  "prompt_used": g.get("prompt_used"), "wall_seconds": g.get("wall_seconds")}, indent=1))
    shutil.rmtree(work, ignore_errors=True)
    print(f"music: {seconds:.1f}s, seed {cand['seed']} → {out_dir / 'music.wav'}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit_dir")
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--bpm", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--force", action="store_true")
    asyncio.run(run(ap.parse_args()))


if __name__ == "__main__":
    main()
