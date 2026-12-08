import json, sys, os
src, out = sys.argv[1], sys.argv[2]
j = json.load(open(src))
words, lines = [], []
for s in j["sentences"]:
    lines.append(f"[{int(s['start']//60):02d}:{s['start']%60:04.1f}] {s['text'].strip()}")
    for t in s["tokens"]:
        txt = t["text"]
        if txt.startswith(" ") or not words or words[-1].get("_sent") != id(s):
            words.append({"text": txt.strip(), "start": round(t["start"], 2), "end": round(t["end"], 2), "_sent": id(s)})
        else:
            words[-1]["text"] += txt; words[-1]["end"] = round(t["end"], 2)
words = [{k: v for k, v in w.items() if k != "_sent"} for w in words if w["text"]]
json.dump(words, open(os.path.join(out, "words.json"), "w"))
open(os.path.join(out, "transcript.txt"), "w").write("\n".join(lines) + "\n")
print(len(words), "words,", len(lines), "lines")
