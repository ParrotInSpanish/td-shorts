"""Hand-refine a LifeAndTeachings edl.json by phrase instead of by timestamp, and enforce the house rules.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from edl_tools import Edit
    x = Edit("<edit dir>/edl.json")          # always starts from edl.plan.json (re-runnable)
    O, I, Q, CH, L, B, ST, board = x.kit()   # scene builders
    board([(x.t0("the phrase"), I("lamp", "TITLE")), ...], end_time)
    x.save()                                  # applies the rules, prints the talking-head share

House rules enforced in save():
  1. Animations may run while the speaker talks about Christ; they must never picture Him. Nothing is trimmed:
     save() lists the image scenes that run over those lines (christ_spans) so each is looked at again.
  2. Talking head about 35% of the runtime (30-40% accepted), animations about 65%.
  3. Talking-head stretches get accented words: an emphasised caption at least every ~4 s (auto-added if missing).
  4. Image names and prompts must not name Christ, the cross or crucifixion imagery (safe_text raises). Words set
     as type (quote lines, titles, scripture cards) may name Him.
"""
import json, os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ rule 1 + 4: Christ guard
# Spoken references to Christ (matched on the transcript, case-insensitive). Scenes may run over them; a picture
# shown there must not be of Him, so save() lists the image scenes on these lines for a second look.
CHRIST_WORDS = [
    r"jesus", r"christ", r"christ's", r"messiah", r"messiah's", r"saviou?r", r"son of god", r"son of man",
    r"lamb of god", r"the lamb", r"lord jesus", r"our lord", r"the lord", r"nazarene", r"emmanuel", r"immanuel",
    r"cross", r"crucif\w*", r"calvary", r"golgotha", r"resurrect\w*", r"risen", r"empty tomb",
]
# Words that may never appear in an image prompt or an image file name.
BANNED_VISUAL = [
    r"jesus", r"christ", r"messiah", r"saviou?r", r"son of god", r"lamb of god", r"cross(es)?\b", r"crucif\w*",
    r"crucifix", r"calvary", r"golgotha", r"halo", r"crown of thorns", r"nails? (in|through)", r"stigmata",
    r"empty tomb", r"resurrect\w*", r"nativity", r"manger", r"apostle", r"disciple", r"last supper", r"sacred heart",
    r"\binri\b", r"shroud", r"rood", r"altar", r"church (cross|steeple)", r"steeple", r"divine figure", r"robed teacher",
]
# Common phrases that contain "cross" but are not the cross
CROSS_OK = [r"cross my mind", r"across", r"crossing", r"crossed", r"cross-?examin\w*", r"crossroads?", r"cross the line"]


def safe_text(text: str) -> str:
    """Raise if an image prompt / image file name would depict Christ, the cross or similar. Returns text."""
    t = text.lower()
    for ok in CROSS_OK:
        t = re.sub(ok, " ", t)
    for pat in BANNED_VISUAL:
        if re.search(pat, t):
            raise ValueError(f"house rule: no depictions of Christ, the cross or similar ({pat!r} in {text!r})")
    return text


def snap_segments(segs, fps):
    """Put every shot boundary on a whole frame of the source AND of the output.
    A rounding gap between two shots is one black frame; and when a zoom change splits a sentence, its two shots must
    meet at the very same source frame, or the voice skips or repeats 5-30 ms mid-word (the footage plays from the
    nearest source frame). Shots that continue each other (a zoom change) share one rounded boundary; a real cut
    keeps its own ends."""
    acc = 0
    for i, sg in enumerate(segs):
        prev = segs[i - 1] if i else None
        if prev is not None and abs(sg["srcStart"] - prev["_e"]) < 0.06:
            f0 = prev["_fe"]                                   # a continuation: start where the last shot ended
        else:
            f0 = round(sg["srcStart"] * fps)
        f1 = max(f0 + 1, round(sg["srcEnd"] * fps))
        sg["_e"] = sg["srcEnd"]; sg["_fe"] = f1
        sg["srcStart"], sg["srcEnd"], sg["outStart"] = round(f0 / fps, 4), round(f1 / fps, 4), round(acc / fps, 4)
        acc += f1 - f0
    for sg in segs: sg.pop("_e", None); sg.pop("_fe", None)
    return segs


def norm(s):
    return re.sub(r"[^a-z0-9%]", "", s.lower())


class Edit:
    TALK_TARGET = (0.30, 0.40)   # rule 2
    ACCENT_GAP = 4.0             # rule 3: seconds of talking head allowed without an accented word

    LOOK = {"footageGrade": "", "footageFx": {"raster": 0.14, "vignette": 0.595}, "grain": 0.2}
    STYLE = {"palette": "teachings", "font": "tablet", "board": True, "calm": True, "sound": "kod", "musicBpm": 96,
             "onTwos": True, "crt": 1, "animSlow": 1.6, "hud": False, "scribble": True, "depthShapes": True,
             "snapText": True, "kinetic": True}

    def __init__(self, path):
        self.path = path
        self.dir = os.path.dirname(path)
        plan = path.replace("edl.json", "edl.plan.json")
        if not os.path.exists(plan): shutil.copy(path, plan)
        self.e = json.load(open(plan))  # always start from the planner's version (re-runnable)
        self.e["cutaways"] = []
        for sg in self.e["segments"]:  # wide->vertical crop is already tight: halve the punch-ins
            sg["zoom"] = round(1 + (sg["zoom"] - 1) * 0.5, 3)
        for g in self.e["captions"]:
            g["style"] = "plain"
            for w in g["words"]:
                w.pop("role", None)
        self.talking = 1.0
        self.notes = []
        self._resumed = False

    @classmethod
    def resume(cls, path):
        """Open the edit AS IT IS NOW (edl.json), not from the plan, for a small change that should keep everything else:
        change what is asked, then x.save(). save() then keeps the edit's own look (vignette, grain, ...) instead of
        resetting it to the house defaults."""
        x = cls.__new__(cls)
        x.path, x.dir = path, os.path.dirname(path)
        x.e = json.load(open(path))
        x.talking, x.notes, x._resumed = 1.0, [], True
        return x

    # ---------------------------------------------------------------- word lookup
    def words(self):
        return [(gi, wi, w) for gi, g in enumerate(self.e["captions"]) for wi, w in enumerate(g["words"])]

    def find(self, phrase, after=0.0):
        target = "".join(norm(t) for t in phrase.split() if norm(t))
        ws = [x for x in self.words() if norm(x[2]["text"])]
        for i in range(len(ws)):
            if ws[i][2]["start"] < after - 1e-6: continue
            acc = ""
            for j in range(i, min(i + 40, len(ws))):
                acc += norm(ws[j][2]["text"])
                if acc == target: return ws[i:j + 1]
                if not target.startswith(acc): break
        raise KeyError(f"phrase not found after {after}: {phrase!r}")

    def t0(self, phrase, after=0.0): return self.find(phrase, after)[0][2]["start"]
    def t1(self, phrase, after=0.0): return self.find(phrase, after)[-1][2]["end"]

    # ---------------------------------------------------------------- captions
    def fix(self, old, new, after=0.0):
        m = self.find(old, after)
        m[0][2]["text"] = (" " if m[0][2]["text"].startswith(" ") else "") + new
        for _, _, w in m[1:]: w["text"] = ""
        for g in self.e["captions"]: g["words"] = [w for w in g["words"] if w["text"] != ""]

    def emph(self, phrase, style="accent", after=0.0):
        """phrase = the main word(s); the rest of their group becomes the small lead line."""
        m = self.find(phrase, after)
        mains = {id(w) for _, _, w in m}
        for gi in sorted({gi for gi, _, _ in m}):
            g = self.e["captions"][gi]; g["style"] = style
            for w in g["words"]: w["role"] = "main" if id(w) in mains else "lead"

    def regroup(self, phrase, after=0.0):
        """Force `phrase` into one caption group."""
        m = self.find(phrase, after); ids = {id(w) for _, _, w in m}
        caps, new = [], None
        for g in self.e["captions"]:
            inside = [w for w in g["words"] if id(w) in ids]
            if not inside: caps.append(g); continue
            before = [w for w in g["words"] if id(w) not in ids and w["start"] < inside[0]["start"]]
            after_ = [w for w in g["words"] if id(w) not in ids and w["start"] > inside[-1]["start"]]
            if before: caps.append({**g, "words": before, "end": before[-1]["end"]})
            if new is None:
                new = {"start": inside[0]["start"], "end": inside[-1]["end"], "style": "plain", "words": []}; caps.append(new)
            new["words"] += inside; new["end"] = inside[-1]["end"]
            if after_: caps.append({**g, "words": after_, "start": after_[0]["start"]})
        self.e["captions"] = caps

    def insert_words(self, words, sizes):
        """words: [(text, start, end)] in output seconds, grouped by `sizes` (for speech whisper skipped)."""
        groups, i = [], 0
        for n in sizes:
            ch = words[i:i + n]; i += n
            groups.append({"start": ch[0][1], "end": ch[-1][2], "style": "plain", "words": [{"text": " " + t, "start": s, "end": e} for t, s, e in ch]})
        self.e["captions"] = sorted(self.e["captions"] + groups, key=lambda g: g["start"])

    def cut_out(self, a, b):
        """Remove output span [a,b) (a stray word at a join) and close the gap."""
        d = b - a; segs = []
        for s in self.e["segments"]:
            L = s["srcEnd"] - s["srcStart"]; o0, o1 = s["outStart"], s["outStart"] + L
            if o1 <= a: segs.append(s); continue
            if o0 >= b: segs.append({**s, "outStart": round(o0 - d, 3)}); continue
            if o0 < a: segs.append({**s, "srcEnd": round(s["srcStart"] + (a - o0), 3)})
            if o1 > b: segs.append({**s, "srcStart": round(s["srcStart"] + (b - o0), 3), "outStart": round(a, 3)})
        self.e["segments"] = [s for s in segs if s["srcEnd"] - s["srcStart"] > 0.02]
        sh = lambda t: t - d if t >= b else (a if t > a else t)
        caps = []
        for g in self.e["captions"]:
            g["words"] = [w for w in g["words"] if not (w["start"] >= a - 1e-6 and w["end"] <= b + 1e-6)]
            if not g["words"]: continue
            for w in g["words"]: w["start"], w["end"] = sh(w["start"]), sh(w["end"])
            g["start"], g["end"] = sh(g["start"]), sh(g["end"]); caps.append(g)
        self.e["captions"] = caps
        self.e["duration"] = round(self.e["duration"] - d, 3)

    def widen_clipped_cuts(self, max_extra=0.3):
        """Open up the planner's silence trims that cut a word off (the same test as cutcheck.py). Outdoors the word
        timing can end a word in the short gap inside it ("up|set"), and the trim then lands mid-word (LT2633,
        2026-11-17). A cut-out made while the voice is still sounding moves later, to where it has died away; a
        cut-in moves earlier, to where the next word's sound begins (at most `max_extra` s each, never into the other
        side's audio). Everything after a widened cut moves later by the time added. Call it right after Edit(...),
        before any scene is placed. Returns the number of cuts widened."""
        import array, math, subprocess
        segs = self.e["segments"]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(self.dir, "video.mp4"), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        pcm = array.array("h"); pcm.frombytes(raw[:len(raw) // 2 * 2]); W = 160   # 10 ms
        env = [10 * math.log10(sum(v * v for v in pcm[i:i + W]) / W / 32768 ** 2 + 1e-12) for i in range(0, len(pcm) - W, W)]
        if not env: return 0
        srt = sorted(env); floor = srt[int(len(srt) * .05)]; speech = srt[int(len(srt) * .95)]
        lv = lambda t0, t1: max(env[max(0, int(t0 * 100)):max(int(t0 * 100) + 1, int(t1 * 100))] or [-120])
        sounding = floor + 0.5 * (speech - floor); quiet = floor + 0.3 * (speech - floor)
        adds = []   # (output time of the cut, seconds added)
        for i in range(len(segs) - 1):
            s, nxt = segs[i], segs[i + 1]
            if abs(nxt["srcStart"] - s["srcEnd"]) < 0.06: continue          # a zoom change inside a sentence, not a cut
            at = s["outStart"] + s["srcEnd"] - s["srcStart"]
            if lv(s["srcEnd"] - 0.03, s["srcEnd"]) - speech > -24 and lv(s["srcEnd"], s["srcEnd"] + 0.12) > sounding:
                lim = min(nxt["srcStart"] - 0.03, s["srcEnd"] + max_extra)
                # start from the loudest moment just past the cut (a short dip can sit between the cut and the sound)
                k0 = int(s["srcEnd"] * 100); k = max(range(k0, min(len(env), k0 + 12)), key=lambda j: env[j], default=k0)
                while k < int(lim * 100) and k < len(env) and env[k] > quiet: k += 1
                new = min(lim, k / 100 + 0.04)
                if new - s["srcEnd"] > 0.005: adds.append((at, new - s["srcEnd"])); s["srcEnd"] = round(new, 3)
            if lv(nxt["srcStart"], nxt["srcStart"] + 0.03) - speech > -24 and lv(nxt["srcStart"] - 0.12, nxt["srcStart"]) > sounding:
                lim = max(s["srcEnd"] + 0.03, nxt["srcStart"] - max_extra)
                k1 = int(nxt["srcStart"] * 100); k = max(range(max(0, k1 - 12), k1), key=lambda j: env[j], default=k1 - 1)
                while k > int(lim * 100) and env[k] > quiet: k -= 1
                new = max(lim, k / 100 - 0.03)
                if nxt["srcStart"] - new > 0.005: adds.append((at, nxt["srcStart"] - new)); nxt["srcStart"] = round(new, 3)
        acc = 0.0
        for s in segs: s["outStart"] = round(acc, 4); acc += s["srcEnd"] - s["srcStart"]
        for t, d in sorted(adds, reverse=True):   # later cuts first, so an earlier shift never moves a later cut's time
            for g in self.e["captions"]:
                for w in g["words"]:
                    if w["start"] >= t - 1e-6: w["start"] = round(w["start"] + d, 3); w["end"] = round(w["end"] + d, 3)
                g["start"], g["end"] = g["words"][0]["start"], g["words"][-1]["end"]
        self.e["duration"] = round(acc, 3)
        if adds: self.notes.append(f"cuts: {len(adds)} silence trim edge(s) moved off the voice ({sum(d for _, d in adds):.2f} s added)")
        return len(adds)

    # ---------------------------------------------------------------- rule 1: where he talks about Christ
    def christ_spans(self, pad_before=0.6, pad_after=1.2):
        """Output-time spans where the speaker refers to Christ (whole caption group + padding), merged."""
        ws = [w for g in self.e["captions"] for w in g["words"]]
        text = " ".join(norm(w["text"]) or "_" for w in ws)
        spans = []
        for pat in CHRIST_WORDS:
            words = pat.split()
            n = len(words)
            for i in range(len(ws) - n + 1):
                seq = " ".join(norm(w["text"]) for w in ws[i:i + n])
                if re.fullmatch(" ".join(words), seq):
                    phrase = " ".join(w["text"].strip().lower() for w in ws[max(0, i - 2):i + n + 3])
                    if any(re.search(ok, phrase) for ok in CROSS_OK): continue
                    g = next(g for g in self.e["captions"] if ws[i] in g["words"])
                    spans.append([max(0, g["start"] - pad_before), g["end"] + pad_after])
        spans.sort(); out = []
        for s in spans:
            if out and s[0] <= out[-1][1] + 0.8: out[-1][1] = max(out[-1][1], s[1])
            else: out.append(s)
        return [(round(a, 2), round(b, 2)) for a, b in out]

    # ---------------------------------------------------------------- scene builders
    @staticmethod
    def _th(th):
        if not th: return {}
        if isinstance(th, str): th = (th,)
        d = {"kind": th[0]}
        for o in th[1:]: d[o] = True
        return {"thread": d}

    def _said(self, text, a, b):
        """When `text` (or its most distinctive word) starts being spoken inside [a, b); None if never."""
        cands = [text] + sorted([w for w in re.split(r"[^A-Za-z0-9']+", text) if len(w) > 2], key=len, reverse=True)
        for ph in cands:
            try:
                t = self.t0(ph, max(0, a - 0.3))
                if t < b - 0.2: return round(max(a, t), 2)
            except KeyError: pass
        return None

    def _add(self, c, th=None, deco=None):
        c["start"], c["end"] = round(c["start"], 2), round(c["end"], 2)
        if isinstance(c.get("src"), str): safe_text(c["src"])  # rule 4: pictures only; words set as type may name Him
        # titles fade in only when he says them; a title he never says is dropped (captions carry the words)
        if c["type"] == "object" and c.get("word"):
            t = self._said(c["word"], c["start"], c["end"])
            if t is None: c.pop("word")
            else: c["wordAt"] = t
        if c["type"] in ("chart", "list") and c.get("title"):
            t = self._said(c["title"], c["start"], c["end"])
            if t is not None: c["titleAt"] = t
        if c["type"] == "banner":
            t = self._said(c["word"], c["start"], c["end"])
            if t is not None: c["at"] = t
        c.update(self._th(th))
        if deco: c["deco"] = deco
        elif th and c["type"] in ("object", "list", "banner", "statcard", "chart"): c["deco"] = "none"
        self.e["cutaways"].append(c)

    def chips(self, title, a, b, items):
        self._add({"type": "chips", "start": a, "end": b, "title": title, "items": [{"text": t, "at": round(at, 2)} for t, at in items]})

    def stat(self, lead, value, a, b, th=None, deco=None):
        self._add({"type": "statcard", "start": a, "end": b, "lead": lead, "value": value}, th, deco)

    def banner(self, lead, word, a, b, th=None, deco=None):
        """Removed from this skill (2026-11-13): the banner block (a solid column widening into a trapezoid with the
        word on it) read as a strange graphic. Use an ink drawing with a key phrase, or a quote scene, instead."""
        raise ValueError("the banner graphic is not part of the LifeAndTeachings style: use I(<drawing>) with x.emph(<key phrase>) or Q(...) instead")

    def lst(self, title, a, b, items, th=None, deco=None):
        self._add({"type": "list", "start": a, "end": b, "title": title, "items": [{"text": t, "at": round(at, 2)} for t, at in items]}, th, deco)

    def obj(self, src, a, b, motion="rise", word=None, halftone=False, th=None, deco=None, ink=False, size=None):
        """ink=True: a black-ink drawing on white, multiplied onto the paper (no cutout needed)."""
        c = {"type": "object", "start": a, "end": b, "src": src, "motion": motion, "halftone": halftone}
        if word: c["word"] = word
        if ink: c["blend"] = "multiply"
        if size: c["size"] = size
        self._add(c, th, deco or "none")

    def quote(self, a, b, lines, th=None, align="left"):
        """lines: (text, role[, phrase[, fx]]) with role big | accent | danger | serif | small; each line appears when
        `phrase` (default: its own text) is spoken, searched from the previous line's time on. role "danger" sets the
        line in the palette's red (a line that names evil); fx "sway" makes the line move gently as if in a light wind."""
        out, after = [], a - 0.4
        for l in lines:
            text, role = l[0], l[1]
            try: at = self.t0(l[2] if len(l) > 2 else text, max(0, after))
            except KeyError: at = max(a, after)
            at = max(a, at); after = at
            out.append({"text": text, "role": role, "at": round(at, 2), **({"fx": l[3]} if len(l) > 3 and l[3] else {})})
        self._add({"type": "quote", "start": a, "end": b, "lines": out, "align": align}, th, "none")

    def chart(self, kind, a, b, th=None, deco=None, **kw):
        self._add({"type": "chart", "start": a, "end": b, "kind": kind, **kw}, th, deco)

    def broll(self, src, a, b):
        self._add({"type": "broll", "start": a, "end": b, "src": src})

    def line(self, start, fork=None, lane=None, labels=None):
        """Board line for the scene that starts at `start`: fork=<seconds> splits the line in two at that spoken
        moment (two lanes then run through the following scenes of the board); lane="upper"|"lower" keeps one lane
        bright in this scene and fades the other. labels=(upper, lower[, upper_at, lower_at]) on a fork names the two
        lanes; each name rides just behind its lane's head and fades in when it is spoken."""
        self._lines = getattr(self, "_lines", []) + [(start, fork, lane, labels)]

    def scripture(self, ref, text, a, b, version=None, partial=None, variant="A"):
        """A scripture card inside the video: the reference, the verse and its translation on the paper (layout A).
        text is King James Version wording unless the speaker names another translation (then pass version= and use
        the wording he read). partial="start"|"end"|"both" when he quotes only part of the verse: pass just that part
        and the card reads "...quote...". Usable in board(): (t, lambda a, b: x.scripture(ref, text, a, b))."""
        from scripture_cards import card_text
        c = {"type": "scripture", "start": a, "end": b, "ref": ref, "text": card_text({"text": text, "partial": partial}), "variant": variant}
        if version: c["version"] = version
        self._add(c, None, "none")

    def kit(self):
        """Short scene builders for board(): each returns fn(a, b)."""
        O = lambda src, **k: (lambda a, b: self.obj(src, a, b, k.pop("motion", "rise"), **k))
        I = lambda name, word=None, **k: (lambda a, b: self.obj("media/ink/" + safe_text(name) + ".png", a, b, k.pop("motion", "rise"), word, ink=True, **k))
        Q = lambda *lines, **k: (lambda a, b: self.quote(a, b, list(lines), **k))
        CH = lambda kind, **k: (lambda a, b: self.chart(kind, a, b, **k))
        L = lambda title, items, **k: (lambda a, b: self.lst(title, a, b, items, **k))
        B = lambda lead, word, **k: (lambda a, b: self.banner(lead, word, a, b, **k))
        ST = lambda lead, value, **k: (lambda a, b: self.stat(lead, value, a, b, **k))

        def board(items, end):
            """Chained scenes on one connected sheet; each runs until the next one starts."""
            for (a, fn), nxt in zip(items, items[1:] + [(end, None)]):
                assert nxt[0] - a > 0.9, f"scene at {a:.2f} is only {nxt[0] - a:.2f}s long"
                fn(a, nxt[0])
        return O, I, Q, CH, L, B, ST, board

    # ---------------------------------------------------------------- save + rules
    def _apply_christ_rule(self):
        """Animations may run while he speaks about Christ; they must never picture Him. Nothing is trimmed or dropped:
        this records the spans and names the image scenes over them, so each drawing gets a second look."""
        spans = self.christ_spans()
        self.e["christSpans"] = spans
        if not spans: return
        over = [c for c in self.e["cutaways"] if c.get("src") and any(c["start"] < b and c["end"] > a for a, b in spans)]
        note = f"Christ lines: {len(spans)} span(s); scenes stay up over them"
        if over:
            names = ", ".join(f"{os.path.basename(c['src'])} @{c['start']:.1f}s" for c in over)
            note += f". CHECK BY EYE that none of these {len(over)} image scene(s) pictures Him: {names}"
        self.notes.append(note)

    def _apply_hook_rule(self):
        """The opening is always talking head: the cold-open hook, or (no hook marked) at least the first 3 s,
        extended to the end of the caption group running at 3 s. Its biggest word is accented."""
        hook = self.e.get("hookEnd")
        if not hook:
            g3 = next((g for g in self.e["captions"] if g["end"] >= 3.0), None)
            hook = round(max(3.0, g3["end"] + 0.15) if g3 else 3.0, 2)
        before = len(self.e["cutaways"])
        self.e["cutaways"] = [c for c in self.e["cutaways"] if c["end"] > hook + 0.05]
        # a scene may start right at the hook's cut (the flash) when that comes sooner: a broadcast source can cut from
        # the hook straight onto a slide, which otherwise showed for a few frames (Four Horsemen clip 5, 2026-11-30)
        cut = next((t["at"] for t in self.e.get("extraTrans") or [] if hook - 0.15 <= t["at"] < hook + 0.25), None)
        floor = round(cut if cut is not None else hook + 0.25, 2)
        for c in self.e["cutaways"]:
            if c["start"] < floor: c["start"] = floor
        self.e["cutaways"] = [c for c in self.e["cutaways"] if c["end"] - c["start"] >= 1.0]
        hg = [g for g in self.e["captions"] if g["start"] < hook]
        if hg and not any(g["style"] != "plain" for g in hg):
            ws = [w for g in hg for w in g["words"] if len(norm(w["text"])) > 3]
            if ws:
                best = max(ws, key=lambda w: len(norm(w["text"])))
                g = next(g for g in hg if best in g["words"]); g["style"] = "accent"
                for w in g["words"]: w["role"] = "main" if w is best else "lead"
        self.notes.append(f"hook: first {hook:.1f}s kept on the talking head ({before - len(self.e['cutaways'])} scene(s) removed)")

    def hook(self, last_words, transition="flash"):
        """Mark the cold-open hook: pass the last words of the hook line (it is the first thing said in the clip).
        A transition (flash, the default | wipe | bloom | None) covers the hard cut from the hook into the clip; the cut's place
        comes from hook.json (written by cut_clips.py, copied in by lifeandteachings.sh)."""
        self.e["hookEnd"] = round(self.t1(last_words) + 0.15, 2)
        self.e.pop("extraTrans", None)
        hj = os.path.join(self.dir, "hook.json")
        if transition and os.path.exists(hj):
            src = json.load(open(hj))["hookEnd"]  # seconds into the clip file
            sg = next((g for g in self.e["segments"] if g["srcStart"] <= src < g["srcEnd"]), None)
            at = sg["outStart"] + src - sg["srcStart"] if sg else next((g["outStart"] for g in self.e["segments"] if g["srcStart"] >= src), None)
            if at is not None: self.e["extraTrans"] = [{"at": round(at, 3), "kind": transition}]
        elif transition:
            self.notes.append("hook: no hook.json next to the edit, so no transition after the hook")

    def _apply_accent_rule(self):
        cover = [(c["start"], c["end"]) for c in self.e["cutaways"] if c["type"] not in ("chips",)]
        covered = lambda t: any(a <= t < b for a, b in cover)
        last, added = 0.0, 0
        for g in self.e["captions"]:
            if covered(g["start"]): last = g["end"]; continue
            if g["style"] != "plain": last = g["end"]; continue
            if g["start"] - last >= self.ACCENT_GAP:
                # accent the longest content word of this group
                ws = [w for w in g["words"] if len(norm(w["text"])) > 3]
                if ws:
                    best = max(ws, key=lambda w: len(norm(w["text"])))
                    g["style"] = "accent" if added % 2 == 0 else "emph"
                    for w in g["words"]: w["role"] = "main" if w is best else "lead"
                    added += 1; last = g["end"]
        if added: self.notes.append(f"accent rule: {added} talking-head word(s) auto-accented")

    # House spelling (Lucas, 2026-12-01: "Our style right now is to capitalize Earth"). Captions and quote lines only;
    # scripture cards keep the KJV text as printed.
    HOUSE_SPELLING = [(re.compile(r"\bearth\b"), "Earth")]

    def _apply_house_spelling(self):
        for g in self.e["captions"]:
            for w in g["words"]:
                for rx, rep in self.HOUSE_SPELLING: w["text"] = rx.sub(rep, w["text"])
        for c in self.e["cutaways"]:
            if c["type"] == "quote":
                for l in c["lines"]:
                    for rx, rep in self.HOUSE_SPELLING: l["text"] = rx.sub(rep, l["text"])

    def save(self):
        if os.path.exists(os.path.join(self.dir, "video.graded.mp4")): self.e["video"] = "video.graded.mp4"
        if getattr(self, "_resumed", False):   # an edit reopened with resume() keeps its own look
            for k, v in {**self.LOOK, **self.STYLE}.items(): self.e.setdefault(k, v)
        else:
            self.e.update(self.LOOK); self.e.update(self.STYLE)
        snap_segments(self.e["segments"], self.e.get("fps", 30))
        for start, fork, lane, labels in getattr(self, "_lines", []):
            c = min(self.e["cutaways"], key=lambda c: abs(c["start"] - start))
            if fork is not None: c["fork"] = round(fork, 2)
            if lane: c["lane"] = lane
            if labels:  # (upper, lower[, upper_at, lower_at]): what each lane of the fork is, riding with it
                u, l = labels[0], labels[1]
                c["labels"] = {"upper": u, "lower": l, **({"upperAt": round(labels[2], 2)} if len(labels) > 2 else {}), **({"lowerAt": round(labels[3], 2)} if len(labels) > 3 else {})}
        self._apply_christ_rule()
        self._apply_hook_rule()
        cs = sorted(self.e["cutaways"], key=lambda c: c["start"])
        paper = ("statcard", "list", "banner", "object", "chart", "quote", "scripture")
        for x, y in zip(cs, cs[1:]):
            if x["type"] in paper and y["type"] in paper and 0 < y["start"] - x["end"] < 0.7:
                x["end"] = y["start"]  # nearly touching paper scenes share one board
            if x["end"] > y["start"] and y["start"] - x["start"] >= 1.0:
                x["end"] = y["start"]
            assert x["end"] <= y["start"], f"overlapping cutaways {x} {y}"
        cyc, k = ["flash", "wipe", "bloom"], 0
        for c in cs:
            if c["type"] in ("cards", "list", "statcard", "bubbles", "banner", "object", "chips", "chart", "quote", "scripture"):
                c["transIn"] = cyc[k % 3]; c["transOut"] = "bloom" if cyc[k % 3] == "bloom" else "cut"; k += 1
        self.e["cutaways"] = cs
        self._apply_accent_rule()
        self._apply_house_spelling()
        for g in self.e["captions"]:
            if g["style"] != "plain" and not any(w.get("role") == "main" for w in g["words"]): g["style"] = "plain"
        cover = sum(c["end"] - c["start"] for c in cs if c["type"] != "chips")
        self.talking = 1 - cover / self.e["duration"]
        lo, hi = self.TALK_TARGET
        if not lo <= self.talking <= hi:
            self.notes.append(f"WARNING talking head {self.talking:.0%} is outside the {lo:.0%}-{hi:.0%} target (35%)")
        json.dump(self.e, open(self.path, "w"), indent=1)
        n = sum(1 for g in self.e["captions"] if g["style"] != "plain")
        print(f"saved {os.path.basename(self.dir)}: {self.e['duration']:.1f}s, {n} accented groups, {len(cs)} cut-aways, talking head {self.talking:.0%}")
        for m in self.notes: print("  " + m)
