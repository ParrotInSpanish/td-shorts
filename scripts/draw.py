#!/usr/bin/env python3
"""Make the black brush-ink drawings for one episode's clips with the Gemini API, inside a hard budget of $1.00 per clip set.

  python3 -I draw.py WORK/drawings.json [--only name,name] [--redo name,name] [--status]

Only needed where the Flow MCP (free drawings, flow_agent_images / flow_generate) is not connected.

Model: gemini-3.1-flash-lite-image ("Nano Banana 2 Lite"), the cheapest Gemini image model: $0.0336 per 1K image,
$0.25 per 1M input tokens (ai.google.dev/gemini-api/docs/pricing, read 2026-12-08). About 29 images fit in $1.
The key: GEMINI_API_KEY in the environment, or a line GEMINI_API_KEY=... in ~/.config/td-shorts/.env (mode 600);
~/.config/kod-vods/.env is read too, so one key serves both skills.
The key is never printed, logged or written anywhere by this script. With no key it stops and says so: ask Lucas.

Each drawing in drawings.json ([{"name", "prompt"}], or {"drawings": [...]}) gets WORK/drawings/<name>.png (1024x1024). The
style block and the style reference image are added to every prompt. What each call really cost (from the token counts
the API returns) is added to WORK/drawings/spend.json; a call that could take the total past the budget is refused.
A drawing that already exists is skipped (free) unless named in --redo.
"""
import argparse, base64, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from td_common import SKILL, safe_text
MODEL = "gemini-3.1-flash-lite-image"
IN_PER_M, OUT_TEXT_PER_M, OUT_IMAGE_PER_M = 0.25, 1.50, 30.00
EST = 0.036          # what one image is expected to cost; a call is refused when spent + EST > BUDGET
BUDGET = 1.00        # dollars per episode's clip set (same cap as kod-vods, 2026-12-08). Not a flag on purpose.
API = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
STYLE = open(os.path.join(SKILL, "assets/ink-style.txt")).read().strip()
REF = base64.b64encode(open(os.path.join(SKILL, "assets/ink-style.jpeg"), "rb").read()).decode()


def key():
    k = os.environ.get("GEMINI_API_KEY")
    for p in ("~/.config/td-shorts/.env", "~/.config/kod-vods/.env"):
        p = os.path.expanduser(p)
        if not k and os.path.exists(p):
            for l in open(p):
                if l.strip().startswith("GEMINI_API_KEY="): k = l.strip().split("=", 1)[1].strip().strip('"\'')
    if not k: sys.exit("NO KEY: ask the user for a Gemini API key. They save it themselves as one line  GEMINI_API_KEY=...  in ~/.config/td-shorts/.env")
    return k


def cost(u):
    img = sum(d.get("tokenCount", 0) for d in u.get("candidatesTokensDetails", []) if d.get("modality") == "IMAGE")
    out = u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
    if not img: img = out            # no breakdown returned: price every output token as image (the dearer rate)
    return (u.get("promptTokenCount", 0) * IN_PER_M + img * OUT_IMAGE_PER_M + max(0, out - img) * OUT_TEXT_PER_M) / 1e6


ap = argparse.ArgumentParser(); ap.add_argument("boards"); ap.add_argument("--only", default=""); ap.add_argument("--redo", default=""); ap.add_argument("--status", action="store_true")
a = ap.parse_args()
work = os.path.dirname(os.path.abspath(a.boards)); os.environ.setdefault("TD_SHORTS_WORK", work); D = os.path.join(work, "drawings"); os.makedirs(D, exist_ok=True)
ledger_p = os.path.join(D, "spend.json")
ledger = json.load(open(ledger_p)) if os.path.exists(ledger_p) else {"model": MODEL, "budget": BUDGET, "spent": 0.0, "calls": []}
draws = json.load(open(a.boards)); draws = draws.get("drawings", []) if isinstance(draws, dict) else draws
only, redo = set(filter(None, a.only.split(","))), set(filter(None, a.redo.split(",")))
todo = [d for d in draws if (not only or d["name"] in only) and (d["name"] in redo or not os.path.exists(os.path.join(D, d["name"] + ".png")))]
for d in draws: safe_text(d["name"]); safe_text(d["prompt"])     # house rules first: a prompt that breaks them stops the run before any money is spent
print(f"budget ${BUDGET:.2f} | spent ${ledger['spent']:.3f} in {len(ledger['calls'])} calls | {len(todo)} to make, about ${len(todo) * EST:.2f}")
if a.status or not todo: sys.exit(0)
if ledger["spent"] + len(todo) * EST > BUDGET:
    fit = int((BUDGET - ledger["spent"]) / EST)
    print(f"! only {fit} of {len(todo)} fit in what is left of the budget: making the first {fit}. Cut the list or reuse drawings.")
    todo = todo[:fit]
K = key()
for d in todo:
    if ledger["spent"] + EST > BUDGET: print("budget reached, stopping"); break
    prompt = safe_text(d["prompt"]).rstrip(". ") + ". " + STYLE
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": REF}}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1", "imageSize": "1K"}}}
    req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": K}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as r: j = json.load(r)
    except urllib.error.HTTPError as e:
        print(f"{d['name']}: HTTP {e.code} {e.read().decode()[:300]}"); continue      # a refused request is not billed
    except Exception as e:
        # no answer came back, so the charge is unknown: count it as a full image to stay under the budget
        ledger["spent"] = round(ledger["spent"] + EST, 4); ledger["calls"].append({"name": d["name"], "cost": EST, "note": f"no response ({type(e).__name__}), counted in full"})
        json.dump(ledger, open(ledger_p, "w"), indent=1); print(f"{d['name']}: failed: {type(e).__name__}"); continue
    c = round(cost(j.get("usageMetadata", {})), 4) or EST
    blob = next((p.get("inlineData") or p.get("inline_data") for cnd in j.get("candidates", []) for p in cnd.get("content", {}).get("parts", []) if p.get("inlineData") or p.get("inline_data")), None)
    ledger["spent"] = round(ledger["spent"] + c, 4); ledger["calls"].append({"name": d["name"], "cost": c, "at": time.strftime("%Y-%m-%d %H:%M"), "image": bool(blob)})
    json.dump(ledger, open(ledger_p, "w"), indent=1)
    if not blob: print(f"{d['name']}: no image returned (${c:.4f})"); continue
    raw = os.path.join(D, d["name"] + ".raw"); open(raw, "wb").write(base64.b64decode(blob["data"]))
    from PIL import Image
    Image.open(raw).convert("RGB").save(os.path.join(D, d["name"] + ".png")); os.remove(raw)
    print(f"{d['name']}: ok ${c:.4f} | total ${ledger['spent']:.3f}")
print(f"spent ${ledger['spent']:.3f} of ${BUDGET:.2f} on this clip set ({len(ledger['calls'])} calls). Look at every drawing before using it.")
