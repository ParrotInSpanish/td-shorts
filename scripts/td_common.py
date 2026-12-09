"""Shared start and end of every td-shorts storyboard: vertical Trumpet Daily clips in the crimson campaign look.

Look (set on the GTA 6 clips, 2026-11-18, kept for other episodes from 2026-11-24): crimson palette, ember-noir grade
baked into video.graded.mp4 by prep.py, connected paper boards with black brush-ink drawings, Tablet Gothic Narrow +
Abril only, under about 30% talking head, dark trailer music.

A storyboard is one script per clip in WORK/boards/:

    import sys, os
    sys.path.insert(0, os.path.expanduser("~/.claude/skills/td-shorts/scripts"))
    from td_common import *
    SLUG = "01-some-title"
    inks(SLUG, "empty_chair", "ledger")
    x = start(SLUG)
    O, I, Q, CH, L, _B, ST, board = x.kit()
    ...
    done(x, SLUG, track=4)

WORK is the folder above the script's folder (override with TD_SHORTS_WORK).
"""
import array, glob, json, os, subprocess, sys

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_lt():
    """The engine and helper scripts: bundled under lt/ (after setup.sh), or a LifeAndTeachings skill on this Mac."""
    cands = [os.environ.get("TD_SHORTS_LT"), os.path.join(SKILL, "lt"), os.path.expanduser("~/.claude/skills/LifeAndTeachings")]
    for c in cands:
        if c and os.path.isdir(os.path.join(c, "engine", "node_modules")): return c
    sys.exit("the engine is not installed: run  bash " + os.path.join(SKILL, "scripts/setup.sh"))


LT = _find_lt()
EDITS = os.path.join(LT, "engine/public/edits")
sys.path.insert(0, os.path.join(LT, "scripts"))
from edl_tools import Edit, norm, safe_text  # noqa: E402
from PIL import Image, ImageOps, ImageChops, ImageDraw  # noqa: E402

WORK = os.environ.get("TD_SHORTS_WORK") or os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0] or ".")))
# TD_LOOK=teachings switches to the Life and Teachings short-clip style guide v1.1: teachings palette (blue on gold),
# Deep Blue ink, a light natural grade instead of ember-noir, speaker on camera 30-40%. Default: the crimson TD look.
LOOK_NAME = os.environ.get("TD_LOOK", "crimson")
TEACHINGS = LOOK_NAME == "teachings"
if TEACHINGS:
    GRADE = "eq=contrast=1.04:saturation=0.97"
    INK = (3, 101, 140, 255)   # Deep Blue #03658C on Paper Gold
else:
    GRADE = open(os.path.join(SKILL, "assets/ember-noir.filter")).read().strip()
    INK = (38, 32, 32, 255)   # near-black warm ink on the crimson palette's paper


def slug_of(name):
    """The edit slug the pipeline gives a clip file name (lower case, dashes, 40 characters at most)."""
    import re
    return re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(name))[0].lower()).strip("-")[:40] or "edit"


def _spans(slug):
    p = os.path.join(WORK, "layout.json")
    return json.load(open(p)).get(slug, []) if os.path.exists(p) else []


class TdEdit(Edit):
    TALK_TARGET = (0.30, 0.40) if TEACHINGS else (0.15, 0.32)   # L&T: 30-40% speaker; TD: under 30% talking head
    LOOK = {"footageGrade": "", "footageFx": {"raster": 0.14, "vignette": 0.5}, "grain": 0.2}
    STYLE = {**Edit.STYLE, "palette": "teachings" if TEACHINGS else "crimson", "musicBpm": 90}

    def endcard(self, secs=4.0, logo=None, reveal=60, size=0.72, raster=0.3):
        """The td-vod intro's last board, after the last word: the Trumpet Daily wordmark in its own colours on the paper
        sheet with the red line, brushed on slowly (`reveal` frames, about 2 s). The edit grows by `secs`; the music
        plays on under it. Call it once, after the rest of the storyboard and before done()."""
        d0 = round(self.e["duration"], 3)
        logo = logo or os.path.join(SKILL, "assets/td-wordmark.png")
        d = os.path.join(self.dir, "media", "ink"); os.makedirs(d, exist_ok=True)
        im = Image.open(logo).convert("RGBA")           # transparent ground (a white one also works: it is multiplied)
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        im.save(os.path.join(d, "td-logo.png"))
        self.e["duration"] = round(d0 + secs, 3)
        *_, board = self.kit()
        board([(d0, lambda a, b: self.obj("media/ink/td-logo.png", a, b, "rise", None, ink=True, size=size))], d0 + secs)
        self.e["cutaways"][-1].update(reveal=reveal, centerY=0.54)   # centred in the frame (0.54: the scene lifts it a little)
        self.e.setdefault("rasterSpans", []).append({"start": d0, "end": round(d0 + secs, 3), "amount": raster})   # scanlines over the board
        return d0

    def clip(self, src, a, b, **kw):
        """A b-roll cut-away (BrollCutaway in the engine): focus, rate, zoom, fit, push, badge, shots."""
        self.e["cutaways"].append({"type": "broll", "start": round(a, 2), "end": round(b, 2), "src": src, **kw})

    def logo(self, phrase, image, after=0.0, width=460, y=0.62):
        """Show an image (a logo) over the talking head while he says `phrase`, in place of those caption words."""
        rel = "media/" + os.path.basename(image); dst = os.path.join(self.dir, rel)
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True); subprocess.run(["cp", os.path.expanduser(image), dst], check=True)
        m = self.find(phrase, after); ids = {id(w) for _, _, w in m}
        a, b = m[0][2]["start"], m[-1][2]["end"]
        nxt = min([w["start"] for g in self.e["captions"] for w in g["words"] if w["start"] >= b - 1e-6 and id(w) not in ids] or [b + 0.6])
        caps_ = []
        for g in self.e["captions"]:
            g["words"] = [w for w in g["words"] if id(w) not in ids]
            if g["words"]:
                g["start"], g["end"] = g["words"][0]["start"], g["words"][-1]["end"]; caps_.append(g)
        self.e["captions"] = caps_
        self.e.setdefault("overlays", []).append({"src": rel, "start": round(a - 0.05, 2), "end": round(min(b + 0.25, nxt - 0.02), 2), "width": width, "y": y})

    def credit(self, text, a, b):
        """Keep a source credit on screen from a to b (output seconds) the whole time another outlet's footage or audio
        plays. Drawn on top of everything, boards included."""
        self.e.setdefault("credits", []).append({"text": text, "start": round(max(0.0, a), 2), "end": round(min(b, self.e["duration"]), 2)})

    def retime(self, phrase, after, times):
        """The transcriber crammed these words together (a news montage with music under it): give each word its real
        (start, end) in output seconds, then tidy the caption groups (a gap over 1.2 s splits a group)."""
        m = self.find(phrase, after); assert len(m) == len(times), (len(m), len(times))
        for (_, _, w), (a, b) in zip(m, times): w["start"], w["end"] = round(a, 3), round(b, 3)
        caps_ = []
        for g in self.e["captions"]:
            ws = sorted(g["words"], key=lambda w: w["start"]); run = [ws[0]] if ws else []
            for w in ws[1:]:
                if w["start"] - run[-1]["end"] > 1.2: caps_.append({**g, "words": run, "start": run[0]["start"], "end": run[-1]["end"]}); run = []
                run.append(w)
            if run: caps_.append({**g, "words": run, "start": run[0]["start"], "end": run[-1]["end"]})
        self.e["captions"] = sorted(caps_, key=lambda g: g["start"])

    def wide(self, file, a, b, t=0.0, name=None, who=None, views=None, followers=None, push=None, rate=None, exclude=()):
        """Outside footage as the whole 16:9 frame in a window, from `t` s into `file`. `who` puts a name on it; the
        badge shows `views` when that is 3,000,000 or more, otherwise `followers` (written in full with a plus)."""
        name = name or "w-" + norm(os.path.splitext(os.path.basename(file))[0])[:24].replace(" ", "-") + f"-{int(t * 10)}"
        need = (b - a) * (rate or 1)
        path = broll(self.slug, name, file, t, need + 0.4, size=(1920, 1080), exclude=exclude)
        have = _dur(os.path.join(self.dir, path))
        if have < need - 0.05: print(f"  ! window {name}: the file is {have:.1f}s, shorter than its {need:.1f}s window (source ran out)")
        badge = None
        if who:
            badge = {"channel": who, "at": round(a + 0.2, 2)}
            if views and views >= 3000000: badge["views"] = views
            elif followers: badge.update({"views": followers, "unit": "+", "label": "followers"})
        self.clip(path, a, b, fit="wide", **({"badge": badge} if badge else {}), **({"push": push} if push else {}), **({"rate": rate} if rate else {}))

    def cover(self, file, a, b, t=0.0, centre=0.5, name=None, rate=None, exclude=()):
        """Outside footage full screen: a vertical crop centred on `centre` (fraction of the source width)."""
        name = name or "c-" + norm(os.path.splitext(os.path.basename(file))[0])[:24].replace(" ", "-") + f"-{int(t * 10)}"
        path = broll(self.slug, name, file, t, (b - a) * (rate or 1) + 0.4, exclude=exclude)
        self.clip(path, a, b, focus=[pos(centre), 0.5], zoom=[1.03, 1.1], **({"rate": rate} if rate else {}))


def start(slug):
    x = TdEdit(os.path.join(EDITS, slug, "edl.json")); x.slug = slug
    if x.e.get("width", 1080) > x.e.get("height", 1920):   # 16:9 td-vod intro: much lighter vignette and bottom fade (Lucas, 2026-12-08)
        x.LOOK = {**TdEdit.LOOK, "footageFx": {"raster": 0.14, "vignette": 0.12}, "footageFade": 0.6}
    x.widen_clipped_cuts()
    clamp_boxed_track(x, slug)
    return x


def clamp_boxed_track(x, slug):
    """Inside a host-box stretch the crop stays centred on the box: following the face past its edge shows the black pad."""
    ft = x.e.get("faceTrack"); worst = 0.0
    if not ft: return worst
    for kind, a, b in _spans(slug):
        if kind != "host": continue
        for i in range(int(a / ft["step"]), min(len(ft["x"]), int(b / ft["step"]) + 1)):
            worst = max(worst, abs(ft["x"][i] - 0.5)); ft["x"][i] = 0.5
    return worst


def layout(x, slug):
    """Boxed stretches of the clip (host box / news montage, found by prep.py) in OUTPUT seconds: [[kind, a, b]]."""
    out = []
    for kind, a, b in _spans(slug):
        for sg in x.e["segments"]:
            lo, hi = max(a, sg["srcStart"]), min(b, sg["srcEnd"])
            if hi - lo > 0.05:
                o = sg["outStart"] + lo - sg["srcStart"]
                if out and out[-1][0] == kind and o - out[-1][2] < 0.08: out[-1][2] = round(o + hi - lo, 2)
                else: out.append([kind, round(o, 2), round(o + hi - lo, 2)])
    return out


def caps(x, slug=None):
    """Print the captions with output times; H / M marks where the picture is boxed (softer talking head there)."""
    box = layout(x, slug) if slug else []
    tag = lambda t: next((k[0].upper() for k, a, b in box if a <= t < b), " ")
    line = ""
    for g in x.e["captions"]:
        line += f' [{g["start"]:.1f}{tag(g["start"])}] ' + " ".join(w["text"].strip() for w in g["words"])
        if len(line) > 150: print(line); line = ""
    print(line); print("boxed:", box, "| duration", x.e["duration"])


def soft_report(x, slug):
    """After save(): how much of the talking head is on boxed (enlarged, softer) footage. Cover it where possible."""
    cs = [(c["start"], c["end"]) for c in x.e["cutaways"] if c["type"] != "chips"]
    left = []
    for kind, a, b in layout(x, slug):
        t = a
        for s, e in sorted(cs):
            if e <= t or s >= b: continue
            if s > t + 0.05: left.append((kind, round(t, 2), round(min(s, b), 2)))
            t = max(t, e)
        if b > t + 0.05: left.append((kind, round(t, 2), round(b, 2)))
    print(f"  boxed footage left on screen: {sum(b - a for _, a, b in left):.1f}s", left)


def finish(x, flash_into_broll=False):
    x.save()
    e = x.e
    if flash_into_broll:   # a flash covers each cut from the speaker into b-roll (boards bring their own transition)
        cs = e["cutaways"]
        extra = [t for t in e.get("extraTrans", []) if t.get("_by") != "broll"]
        for c in cs:
            if c["type"] != "broll": continue
            prev_end = max([o["end"] for o in cs if o["end"] <= c["start"] + 0.01 and o is not c] or [-9])
            if c["start"] - prev_end > 0.3: extra.append({"at": c["start"], "kind": "flash", "_by": "broll"})
        e["extraTrans"] = extra
        json.dump(e, open(x.path, "w"), indent=1)
    for cw in e["cutaways"]:
        print(f'{cw["start"]:6.2f} {cw["end"]:6.2f} {cw["type"]:9} {cw.get("src") or cw.get("title") or ""} {"shots=%d" % len(cw["shots"]) if cw.get("shots") else ""}')
    print("  accents: " + " | ".join(f'{g["start"]:.1f} ' + " ".join(("[" + w["text"].strip() + "]") if w.get("role") == "main" else w["text"].strip() for w in g["words"]) for g in e["captions"] if g["style"] != "plain"))


def done(x, slug, track=None, flash_into_broll=False):
    """Save (house rules applied), report soft boxed footage, install the music bed. track: an album track number,
    a file path, or None to leave the bed alone."""
    finish(x, flash_into_broll)
    soft_report(x, slug)
    if track is not None: music(slug, track)


def ink(slug, **named):
    """Drawings (black ink on white) -> transparent PNGs in the edit's media/ink, inked warm near-black (Deep Blue in the teachings look)."""
    d = os.path.join(EDITS, slug, "media", "ink"); os.makedirs(d, exist_ok=True)
    for name, f in named.items():
        g = ImageOps.autocontrast(Image.open(f).convert("L"), cutoff=1)
        alpha = g.point(lambda v: 0 if v > 225 else min(255, int((225 - v) * 1.4)))
        w, h = g.size; m = int(min(w, h) * 0.07)
        fade = Image.new("L", (w, h), 255); dr = ImageDraw.Draw(fade)
        for k in range(m): dr.rectangle([k, k, w - 1 - k, h - 1 - k], outline=int(255 * (k / m) ** 1.3))
        out = Image.new("RGBA", g.size, INK); out.putalpha(ImageChops.multiply(alpha, fade))
        out.save(os.path.join(d, name.replace("_", "-") + ".png")); print("ink", name)


def inks(slug, *names):
    """Install drawings by name: WORK/drawings/<name>.png|jpg|jpeg (draw.py writes these), or a file listed in
    WORK/ink-map.json ({name: file}, for drawings made elsewhere, e.g. a Flow batch). Use I("<name with dashes>")."""
    mp = os.path.join(WORK, "ink-map.json"); m = json.load(open(mp)) if os.path.exists(mp) else {}
    files = {}
    for n in names:
        f = next((p for p in (os.path.join(WORK, "drawings", n + ext) for ext in (".png", ".jpg", ".jpeg")) if os.path.exists(p)), None) or m.get(n)
        if not f or not os.path.exists(os.path.expanduser(f)): sys.exit(f"drawing '{n}' not found in {WORK}/drawings or ink-map.json")
        files[n] = os.path.expanduser(f)
    ink(slug, **files)


def _dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 0) if os.path.exists(f) else 0.0


def broll(slug, name, src, t, length, crop=None, size=(1280, 720), exclude=()):
    """Cut `length` s of a source clip from `t` into the edit's broll folder: 30 fps, scaled to `size` (after `crop`, an
    ffmpeg crop w:h:x:y in source pixels), ember-noir grade baked in, no audio. Returns the edit-relative path.
    `exclude`: [(a, b)] source ranges that must never be shown (nudity, sexualized shots, beatings); raises on overlap."""
    for a, b in exclude:
        if t < b and t + length > a: raise ValueError(f"b-roll {name}: {t:.1f}-{t + length:.1f}s overlaps excluded {a}-{b}s of {os.path.basename(src)}")
    d = os.path.join(EDITS, slug, "broll"); os.makedirs(d, exist_ok=True)
    out = os.path.join(d, name + ".mp4"); w, h = size
    vf = (f"crop={crop}," if crop else "") + f"fps=30,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}," + GRADE + ",format=yuv420p"
    if _dur(out) < length - 0.1:   # missing, or cut shorter for an earlier, shorter window
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.path.expanduser(src), "-t", str(length), "-an", "-vf", vf,
                        "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-g", "15", "-movflags", "+faststart", out], check=True)
    return f"broll/{name}.mp4"


def pos(centre, w=0.316):
    """objectPosition x (0..1) that centres a 9:16 cover crop of a 16:9 source on `centre` (fraction of its width)."""
    return round(min(1, max(0, (centre - w / 2) / (1 - w))), 3)


def footage_window(x, slug, a, b, name="w-footage"):
    """Show the episode's own footage (a played news clip) from output a to b as a whole 16:9 window, so burned-in
    subtitles and the picture are not chopped by the vertical crop. One file per edit segment, cut from the edit's
    video.mp4 with the grade, so picture and voice stay in sync. Add x.credit(...) for the outlet."""
    d = os.path.join(EDITS, slug); os.makedirs(os.path.join(d, "broll"), exist_ok=True)
    k = 0
    for sg in x.e["segments"]:
        o0, o1 = sg["outStart"], sg["outStart"] + (sg["srcEnd"] - sg["srcStart"]) / (sg.get("speed") or 1)
        lo, hi = max(a, o0), min(b, o1)
        if hi - lo < 0.05: continue
        src0 = sg["srcStart"] + (lo - o0); rel = f"broll/{name}-{k}.mp4"; k += 1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{src0:.3f}", "-i", os.path.join(d, "video.mp4"), "-t", f"{hi - lo + 0.3:.3f}", "-an",
                        "-vf", "fps=30," + GRADE + ",format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-g", "15",
                        "-movflags", "+faststart", os.path.join(d, rel)], check=True)
        x.clip(rel, lo, hi, fit="wide")


def music_dir():
    """The album folder: TD_SHORTS_MUSIC, ~/.config/td-shorts/music, or the OBSIDIAN album where it was first used."""
    for c in (os.environ.get("TD_SHORTS_MUSIC"), "~/.config/td-shorts/music", "~/Downloads/EN113_OBSIDIAN _ Trailer Tension (All main versions)"):
        if c and os.path.isdir(os.path.expanduser(c)) and tracks(os.path.expanduser(c)): return os.path.expanduser(c)
    sys.exit("no music found: see MUSIC.md (put the tracks in ~/.config/td-shorts/music)")


def tracks(d):
    return sorted(f for f in glob.glob(os.path.join(d, "*")) if f.lower().endswith((".mp3", ".wav", ".m4a", ".aif", ".aiff", ".flac")))


def music(slug, track):
    """Install a track as the bed, started so its loudest stretch lands on the clip's closing lines. `track` is a file
    path, or a number: the album track with that number in its name (UPM_EN113_<n>_...), else the n-th file by name."""
    if isinstance(track, str) and os.path.exists(os.path.expanduser(track)): f = os.path.expanduser(track)
    else:
        d = music_dir(); fs = tracks(d)
        f = next((p for p in fs if f"_{int(track)}_" in os.path.basename(p)), None) or fs[(int(track) - 1) % len(fs)]
    dur = json.load(open(os.path.join(EDITS, slug, "edl.json")))["duration"] + 1.5
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "4000", "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h"); a.frombytes(raw[:len(raw) // 2 * 2]); sr = 4000; W = sr * 12
    best = max(range(0, max(1, len(a) - W), sr), key=lambda i: sum(v * v for v in a[i:i + W:8]))
    peak = best / sr + 6
    st = max(0.0, min(len(a) / sr - dur - 2, peak - (dur - 9)))
    subprocess.run(["python3", "-I", os.path.join(LT, "scripts/use_track.py"), os.path.join(EDITS, slug), f, "--start", f"{st:.1f}"], check=True)
    print("music:", os.path.basename(f), f"from {st:.1f}s")
