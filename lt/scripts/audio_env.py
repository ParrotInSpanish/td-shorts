"""Loudness envelope of a recording, and where a word's sound really starts and ends.

Used by retime.py (word starts and ends), cut_clips.py (where a range may be cut) and cutcheck.py. A word's end is
not where whisper says: the voice decays for a while after it (a trailing s, t or breath), and on an outdoor take the
noise hides that decay. sound_end() walks forward from a word's end until the voice has really fallen to the
recording's quiet level, and sound_start() walks back from a word's start to where its sound begins (a breath, a
p or t burst), each within a limit so it never reaches the neighbouring word.
"""
import array, math, subprocess

HOP = 0.01  # 10 ms frames


class Env:
    def __init__(self, path, start=None, end=None):
        cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{start:.3f}"] if start else []) + ["-i", path] + (["-t", f"{end - (start or 0):.3f}"] if end else []) + ["-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        raw = subprocess.run(cmd, capture_output=True).stdout
        pcm = array.array("h"); pcm.frombytes(raw[:len(raw) // 2 * 2]); W = 160
        self.t0 = start or 0.0
        self.db = [10 * math.log10(sum(x * x for x in pcm[i:i + W]) / W / 32768.0 ** 2 + 1e-12) for i in range(0, len(pcm) - W + 1, W)]
        srt = sorted(self.db) or [-90.0]
        self.floor = srt[int(len(srt) * 0.05)]; self.speech = srt[int(len(srt) * 0.95)]
        span = max(6.0, self.speech - self.floor)
        # "quiet": the voice has decayed to near the room or the wind. On a studio take (floor about -72 dB) that is
        # a little over the floor; on a noisy one it sits a bit higher so the noise itself does not count as voice.
        self.quiet = self.floor + (0.22 if self.floor <= -62 else 0.30) * span
        self.loud = self.floor + 0.45 * span   # clearly voiced

    def at(self, t):
        i = int(round((t - self.t0) / HOP))
        return self.db[i] if 0 <= i < len(self.db) else -120.0

    def sound_end(self, t, limit, hold=0.04):
        """First time at or after t where the level stays under `quiet` for `hold` s (never past limit).
        If t is already in quiet, walk BACK to just after the last voiced frame (whisper put the end in the pause)."""
        if self.at(t) < self.quiet:
            k = t
            while k > t - 0.25 and self.at(k - HOP) < self.quiet: k -= HOP
            return round(max(k, t - 0.25), 3)
        k, q = t, 0.0
        while k < limit:
            q = q + HOP if self.at(k) < self.quiet else 0.0
            if q >= hold: return round(min(limit, k - q + HOP), 3)
            k += HOP
        return round(limit, 3)

    def sound_start(self, t, limit, hold=0.04):
        """Last time at or before t where the level has been under `quiet` for `hold` s before it (never before
        limit). If t sits in quiet, walk FORWARD to the first voiced frame (whisper started the word in the pause)."""
        if self.at(t) < self.quiet:
            k = t
            while k < t + 0.25 and self.at(k) < self.quiet: k += HOP
            return round(min(k, t + 0.25), 3)
        k, q = t, 0.0
        while k > limit:
            q = q + HOP if self.at(k - HOP) < self.quiet else 0.0
            if q >= hold: return round(max(limit, k + q - HOP), 3)
            k -= HOP
        return round(limit, 3)

    def quietest(self, a, b):
        """The middle of the quietest 10 ms window in [a, b] (where a cut is least audible)."""
        best, bt = 999.0, (a + b) / 2
        k = a
        while k <= b:
            v = self.at(k)
            if v < best: best, bt = v, k
            k += HOP
        return round(bt + HOP / 2, 3)
