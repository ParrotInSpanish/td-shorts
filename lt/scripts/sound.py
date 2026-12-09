#!/usr/bin/env python3
"""Sound design for a DopeMotion edit, using earshot's launch kit.

Run with earshot's Python (uv tool env):
  "$(head -1 ~/.local/bin/earshot | cut -c3-)" -I sound.py <edit_dir> [--sfx-db 0] [--music-db 0] [--duck-db -10] [--no-music]

What it does
  1. renders (once, cached) the earshot `launch` kit into engine/public/sfx/earshot-launch/
  2. rebuilds the voice in output time from video.mp4 + edl segments (only to measure levels)
  3. turns every visual event in edl.json into a cue with a kit role:
       cards start → whoosh.short   card lands → land      chips → whoosh.short + pop per pill
       broll cut   → snap           pip thumb  → pop       stat caption → hit   statcard → drop
       accent/emph word → tick      serif word → bell
     each take is placed with kit.place (role offset: whoosh peak +37 ms after the cut, pops +4 ms …),
     runs are spaced with kit.space_run, levels come from kit.gain_db against the music bed, capped
     so no effect pokes more than 1 dB over the voice.
  4. ducks the music under speech and steps it down before hits (the kit's mix.stop_down rule)
  5. writes <edit_dir>/fxmix.wav (music + effects, NO voice: Remotion plays the voice from the video)
     and <edit_dir>/cues.json (for `earshot timeline --cues`), and sets edl.audioMix.
"""
from __future__ import annotations

import argparse
import json
import shutil
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
try:
    from earshot.forge import kit      # only needed for sound effects; a music-only mix (--no-sfx) runs without earshot
except ImportError:
    kit = None

SR = 48000
SKILL = Path(__file__).resolve().parent.parent
KIT_DIR = SKILL / "engine" / "public" / "sfx" / "earshot-launch"
EARSHOT = Path.home() / ".local" / "bin" / "earshot"


def ensure_kit() -> dict:
    lock_p = KIT_DIR / "kit.lock.json"
    if not lock_p.is_file():
        KIT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run([str(EARSHOT), "kit", "init", "--preset", "launch", "-o", str(KIT_DIR / "kit.json")], check=True)
        kj = json.loads((KIT_DIR / "kit.json").read_text())
        kj["roles"][ENDING_ROLE] = {"sound": "cut_hit/rumble", "takes": 2, "align": "onset", "bed_db": 10.0, "offset_ms": 0,
                                   "level_db": -3.0, "note": "DopeMotion ending boom (the launch preset leaves this slot off)"}
        kj["off"] = [r for r in kj.get("off", []) if r != ENDING_ROLE]
        (KIT_DIR / "kit.json").write_text(json.dumps(kj, indent=1))
        subprocess.run([str(EARSHOT), "kit", "render", str(KIT_DIR / "kit.json"), "--out", str(KIT_DIR)], check=True)
    return json.loads(lock_p.read_text())


def stereo(y: np.ndarray) -> np.ndarray:
    y = np.asarray(y, dtype=np.float32)
    if y.ndim == 1:
        y = np.stack([y, y], 1)
    return y[:, :2] if y.shape[1] >= 2 else np.repeat(y, 2, 1)


def load(path: Path) -> np.ndarray:
    y, sr = sf.read(str(path), always_2d=True, dtype="float32")
    if sr != SR:
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-ar", str(SR), tmp], check=True)
        y, _ = sf.read(tmp, always_2d=True, dtype="float32")
        os.unlink(tmp)
    return stereo(y)


FADE = 0.006  # seconds faded out and in at every real cut: removes the click of two room tones meeting


def voice_runs(segs):
    """The voice as continuous runs of source: shots that continue each other (a zoom change) are ONE run, so the
    voice plays straight through them with no join at all; only a real cut starts a new run."""
    runs = []
    for s in segs:
        if runs and abs(s["srcStart"] - runs[-1][1]) < 0.002: runs[-1][1] = s["srcEnd"]
        else: runs.append([s["srcStart"], s["srcEnd"]])
    return runs


def silent_side(path: Path):
    """'left' or 'right' when that channel of a stereo recording is (near) silent, else None. LT2631 was recorded with
    the microphone on the left channel only (right at -99 dB): passed through as it is, the voice played in one ear."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-t", "120", "-i", str(path), "-map", "0:a:0", "-af",
                        "astats=measure_perchannel=RMS_level:measure_overall=none", "-f", "null", "-"], capture_output=True, text=True).stderr
    lv = [float(x) if x not in ("-inf", "inf") else -200.0 for x in re.findall(r"RMS level dB: (-?inf|-?[0-9.]+)", r)]
    if len(lv) != 2: return None
    if lv[1] < lv[0] - 30: return "right"
    if lv[0] < lv[1] - 30: return "left"
    return None


SFX_REF_LUFS = -21.8  # the voice level the KOD clicks and whooshes were tuned against


def lufs(path: Path):
    """Integrated loudness (EBU R128) of a file, or None when it is silent."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    v = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r)
    return float(v[-1]) if v and float(v[-1]) > -69 else None


def voice_track(d: Path, edl: dict, out: Path) -> None:
    """The voice as its own track, cut sample-exactly at the planned frames, with a 6 ms fade at each real cut.
    The footage plays muted under it (edl.voiceTrack): video can only start on a source frame, so voice taken from
    the footage jumped up to half a frame at every shot change. A voice recorded on one channel only is put on both."""
    runs = voice_runs(edl["segments"])
    side = silent_side(d / edl["video"])
    centre = {"right": "pan=stereo|c0=c0|c1=c0,", "left": "pan=stereo|c0=c1|c1=c1,"}.get(side, "")
    if side: print(f"voice: the {side} channel of the recording is silent, the voice is put on both channels")
    parts = "".join(f"[0:a]{centre}atrim=start_sample={round(a * SR)}:end_sample={round(b * SR)},asetpts=PTS-STARTPTS,"
                    f"afade=t=in:d={FADE},afade=t=out:st={max(0.0, b - a - FADE):.4f}:d={FADE}[a{i}];" for i, (a, b) in enumerate(runs))
    cat = "".join(f"[a{i}]" for i in range(len(runs))) + f"concat=n={len(runs)}:v=0:a=1[out]"
    script = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False)
    script.write(parts + cat)
    script.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / edl["video"]), "-/filter_complex", script.name,
                    "-map", "[out]", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s24le", str(out)], check=True)
    os.unlink(script.name)


def level(path: Path, t: float):
    """kit.bed_level, or None when there is nothing to measure before t (e.g. a cue at 0 s)."""
    try:
        return kit.bed_level(str(path), t)
    except kit.KitError:
        return None


ENDING_ROLE = "suck"  # kit slot reused for cut_hit/rumble: the deep closing boom every reference reel ends on


def build_cues(edl: dict, text_clicks: str = "group", click_gap: float = 2.2) -> list[tuple[float, str]]:
    """Visual events -> kit roles, following references/sound-analysis.md (measured on the 12 reference reels)."""
    cues: list[tuple[float, str]] = []
    caps = edl["captions"]
    slow = float(edl.get("animSlow", 1.0))
    cards = [c for c in edl["cutaways"] if c["type"] == "cards"]
    biggest = max(cards, key=lambda c: c["end"] - c["start"]) if cards else None
    for c in edl["cutaways"]:
        t = c["type"]
        if t == "cards":
            # refs: whip-pan whoosh (+9 ms) + sub bass drop (+24 ms) on cut-away entries; reverse swell leads the biggest one
            cues += [(c["start"], "whoosh.short"), (c["start"], "drop")]
            if c is biggest:
                cues.append((c["start"], "swell"))
            for g in caps:  # each new card lands on a soft UI pop
                if c["start"] + 0.25 < g["start"] < c["end"] - 0.2:
                    cues.append((g["start"] + 0.22 * slow, "pop"))
            if c.get("label") == "tag" and text_clicks != "off":
                cues.append((c["start"] + 0.05, "click"))
        elif t == "chips":
            cues.append((c["start"], "whoosh.short"))  # fast air whoosh as the rule draws in
            if text_clicks != "off":
                cues.append((c["start"] + 0.1, "click"))  # the title types on
            cues += [(it["at"] + 0.03, "pop") for it in c["items"]]
        elif t == "broll":
            cues.append((c["start"], "whoosh.short"))  # refs: whip-pan whoosh into b-roll
        elif t == "pip":
            cues += [(it["at"] + 0.03, "pop") for it in c["items"]]
        elif t == "statcard":
            cues += [(c["start"], "drop"), (c["start"] + 0.05, "hit")]
        elif t == "chart":  # chart scene: soft whoosh in, a hit when the number lands
            cues += [(c["start"], "whoosh.short"), (c["start"] + 1.3, "hit")]
        elif t == "list":  # pin P1: italic bullets type on -> text clicks
            cues.append((c["start"], "whoosh.short"))
            if text_clicks != "off":
                cues += [(it["at"], "click") for it in c["items"]]
        elif t == "bubbles":  # pin P2: chat bubbles pop
            cues += [(it["at"] + 0.03, "pop") for it in c["items"]]
        elif t == "banner":  # pin P3: strip drops (big whoosh), floor folds out (sub drop)
            cues += [(c["start"], "whoosh.long"), (c["start"] + 0.45 * slow, "drop")]
        elif t == "object":  # pins P1/P4: cutout flies in and lands
            cues += [(c["start"] + 0.1, "whoosh.short"), (c["start"] + 0.2 + 0.35 * slow, "land")]
        # transitions (pins P2/P3/P4): flash / wipe -> whip whoosh, bloom -> reverse swell into the cut
        for when, kind in ((c["start"], c.get("transIn")), (c["end"], c.get("transOut"))):
            if kind in ("flash", "wipe") and not any(abs(when - q) < 0.05 and r == "whoosh.short" for q, r in cues):
                cues.append((when, "whoosh.short"))
            elif kind == "bloom":
                cues.append((when, "swell"))
    no_text = [(c["start"], c["end"]) for c in edl["cutaways"] if c["type"] in ("chips", "statcard", "list", "bubbles", "banner", "chart")]
    hidden = [(c["start"], c["end"]) for c in edl["cutaways"] if c["type"] not in ("broll", "pip")]
    if text_clicks != "off":
        # text appearing -> click (user's choice). Thinned to the reference text-sound rate (~22-27/min):
        # every emphasised group clicks, plain groups only when click_gap s have passed since the last click.
        last = -99.0
        for g in caps:
            if any(a <= g["start"] < b for a, b in no_text):
                continue
            if text_clicks == "word":
                cues += [(w["start"], "click") for w in g["words"]]
                continue
            if g["style"] != "plain" or g["start"] - last >= click_gap:
                cues.append((g["start"], "click"))
                last = g["start"]
    for g in caps:
        main = next((w for w in g["words"] if w.get("role") == "main"), None)
        if not main or any(a <= g["start"] < b for a, b in hidden):
            continue
        role = {"stat": "hit", "serif": "bell"}.get(g["style"])  # refs: punchy impact on numbers, glock sparkle
        if role:
            cues.append((main["start"], role))
    if caps:  # refs: every reel ends on a deep boom with a ~1.75 s ring-out
        cues.append((min(caps[-1]["end"] + 0.12, float(edl["duration"]) - 0.3), ENDING_ROLE))
    return sorted(cues)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit_dir")
    ap.add_argument("--sfx-db", type=float, default=0.0, help="trim on every effect")
    ap.add_argument("--music-db", type=float, default=0.0, help="fixed trim on the music bed (used only with --music-below 0)")
    ap.add_argument("--music-below", type=float, default=15.0, help="the ducked music sits this many LU under the voice (0 = use --music-db)")
    ap.add_argument("--duck-db", type=float, default=-6.0, help="music level under speech (earshot critique: 3-6 dB keeps it audible)")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--click-gap", type=float, default=2.2, help="min seconds between clicks on plain caption groups")
    ap.add_argument("--text-clicks", default="group", choices=["group", "word", "off"],
                    help="click when caption text appears: once per caption group (default), on every word, or off")
    a = ap.parse_args()

    d = Path(a.edit_dir)
    edl = json.loads((d / "edl.json").read_text())
    if kit is None and not a.no_sfx:
        sys.exit("earshot is not installed: run with --no-sfx (music and voice only)")
    lock = ensure_kit() if kit is not None and not a.no_sfx else {"mix": {"stop_down": {"before": []}}, "roles": {}}
    dur = float(edl["duration"])
    n = int((dur + 0.5) * SR)

    tmp = Path(tempfile.mkdtemp())
    voice_p = tmp / "voice.wav"
    voice_track(d, edl, voice_p)

    # ---- music bed, ducked under speech ----
    music_p = d / "audio" / "music.wav"
    music = np.zeros((n, 2), np.float32)
    if music_p.is_file() and not a.no_music:
        m = load(music_p)[:n]
        music[: len(m)] = m
    cr = 200  # control rate (Hz)
    nc = n // (SR // cr) + 2
    target = np.zeros(nc, np.float32)
    for g in edl["captions"]:
        for w in g["words"]:
            target[int(max(0, w["start"] - 0.12) * cr): int((w["end"] + 0.2) * cr)] = a.duck_db
    cues = build_cues(edl, a.text_clicks, a.click_gap)
    for t, role in cues:  # kit mix.stop_down: the music steps down before a hit and comes back with it
        if role in lock["mix"]["stop_down"]["before"]:
            i0, i1 = int(max(0, t - 0.4) * cr), int(t * cr)
            target[i0:i1] = np.minimum(target[i0:i1], a.duck_db - 8)
    gdb = np.zeros_like(target)
    att, rel = np.exp(-1 / (0.06 * cr)), np.exp(-1 / (0.45 * cr))
    for i in range(1, nc):
        k = att if target[i] < gdb[i - 1] else rel
        gdb[i] = k * gdb[i - 1] + (1 - k) * target[i]
    gain = 10 ** ((np.interp(np.arange(n) / SR, np.arange(nc) / cr, gdb) + (0.0 if a.music_below > 0 else a.music_db)) / 20)
    music *= gain[:, None].astype(np.float32)
    v_lufs = lufs(voice_p)
    # the engine's clicks and whooshes (KodSound) follow the voice too: they were set by ear against voices around
    # -21.8 LUFS (LT2627, LT2633); against a quieter voice they stood out by the difference
    if v_lufs is not None:
        edl["sfxGain"] = round(min(1.5, max(0.1, 10 ** ((v_lufs - SFX_REF_LUFS) / 20))), 3)
        print(f"sfx: clicks and whooshes x{edl['sfxGain']} for a voice at {v_lufs:.1f} LUFS")
    if a.music_below > 0 and np.any(music):
        # the music follows the voice: a fixed trim left it 6 dB louder against a quietly recorded voice (LT2631,
        # 2026-11-18, "the music is too loud"), so the ducked bed is set `music_below` LU under the voice instead
        sf.write(tmp / "bed.wav", music, SR)
        v, m = lufs(voice_p), lufs(tmp / "bed.wav")
        if v is not None and m is not None:
            trim = (v - a.music_below) - m
            music *= np.float32(10 ** (trim / 20))
            print(f"music: voice {v:.1f} LUFS, music set {a.music_below:.0f} LU under it ({m + trim:.1f} LUFS, trim {trim:+.1f} dB)")
    sf.write(tmp / "bed.wav", music, SR)

    # ---- effects ----
    fx = np.zeros((n + SR, 2), np.float32)
    placed = []
    if not a.no_sfx:
        by_role: dict[str, list[float]] = {}
        for t, role in cues:
            by_role.setdefault(role, []).append(t)
        spaced = []
        for role, ts in by_role.items():
            r = lock["roles"].get(role)
            if not r:
                continue
            gap = r.get("min_gap_ms")
            spaced += [(t, role) for t in (kit.space_run(ts, gap) if gap else ts)]
        rr: dict[str, int] = {}
        for t, role in sorted(spaced):
            r = lock["roles"][role]
            takes = r["takes"]
            take = takes[rr.get(role, 0) % len(takes)]
            rr[role] = rr.get(role, 0) + 1
            y = load(KIT_DIR / take["file"])
            bed = level(tmp / "bed.wav", max(t, 0.3))
            vlev = level(voice_p, t + 0.25) or level(voice_p, max(t, 0.3))
            if bed is None:
                bed = (vlev - 6) if vlev is not None else -30.0
            g = kit.gain_db(take, r, bed)
            if vlev is not None:
                g = min(g, vlev + 1.0 - take["l50_lufs"])
            g += a.sfx_db
            start = kit.place(take, r, t)
            s0 = int(round(start * SR))
            if s0 < 0:
                y, s0 = y[-s0:], 0
            seg = y[: max(0, len(fx) - s0)] * (10 ** (g / 20))
            fx[s0: s0 + len(seg)] += seg
            placed.append({"t": round(t, 3), "role": role, "sound": r["sound"], "file": take["file"],
                           "start": round(start, 3), "gain_db": round(g, 1)})

    mix = music + fx[:n]
    peak = float(np.max(np.abs(mix))) or 1.0
    ceiling = 10 ** (-1 / 20)
    if peak > ceiling:
        mix *= ceiling / peak
    sf.write(d / "fxmix.wav", mix, SR, subtype="PCM_24")

    fps = edl["fps"]
    (d / "cues.json").write_text(json.dumps({"fps": fps, "events": [
        {"f": int(round(p["t"] * fps)), "kind": p["role"], "id": p["sound"]} for p in placed]}, indent=1))
    (d / "sound.json").write_text(json.dumps({"placed": placed, "music": music_p.is_file() and not a.no_music,
                                               "duck_db": a.duck_db, "sfx_db": a.sfx_db, "music_db": a.music_db}, indent=1))
    edl["audioMix"] = "fxmix.wav"
    edl["audioMixMusicOnly"] = bool(a.no_sfx)  # no earshot effects in the mix: the engine's own synth SFX still play
    shutil.copy(voice_p, d / "voice.wav"); edl["voiceTrack"] = "voice.wav"
    (d / "edl.json").write_text(json.dumps(edl, indent=1))
    roles = {}
    for p in placed:
        roles[p["role"]] = roles.get(p["role"], 0) + 1
    print(f"sound: {len(placed)} effects {roles} | music {'on' if music_p.is_file() and not a.no_music else 'off'} "
          f"| density {len(placed) / max(dur, 1) * 10:.1f}/10s → {d / 'fxmix.wav'}")


if __name__ == "__main__":
    sys.exit(main())
