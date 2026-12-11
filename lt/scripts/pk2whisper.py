#!/usr/bin/env python3
"""Turn a parakeet-mlx JSON transcript into the word-level transcript.json the pipeline reads.

  python3 -I pk2whisper.py <parakeet.json> <transcript.json>

Parakeet gives sentences of sub-word tokens (a token that starts with a space starts a word). retime.py and plan.py
read {"text", "segments": [{"start", "end", "text", "words": [{"word", "start", "end"}]}]}, one segment per sentence,
each word with a leading space.
"""
import json, sys

src, dst = sys.argv[1], sys.argv[2]
j = json.load(open(src))
segs = []
for i, s in enumerate(j.get("sentences", [])):
    words = []
    for t in s.get("tokens", []):
        txt = t["text"]
        if txt.startswith(" ") or not words:
            words.append({"word": " " + txt.strip(), "start": round(t["start"], 3), "end": round(t["end"], 3)})
        else:
            words[-1]["word"] += txt; words[-1]["end"] = round(t["end"], 3)
    words = [w for w in words if w["word"].strip()]
    if words:
        segs.append({"id": i, "start": words[0]["start"], "end": words[-1]["end"], "text": s["text"].strip(), "words": words})
json.dump({"text": " ".join(s["text"] for s in segs), "segments": segs, "language": "en"}, open(dst, "w"), indent=1)
print(sum(len(s["words"]) for s in segs), "words")
