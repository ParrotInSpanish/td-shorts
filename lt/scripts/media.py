#!/usr/bin/env python3
"""Gather photos for a DopeMotion edit from public-domain sources, a folder you choose, or both, then place them.

  python3 -I media.py <edit_dir> [--folder DIR ...] [--pd] [--queries "rocket, book"] [--sources commons,met,nasa]
                      [--per 2] [--max-queries 6] [--no-cutout] [--place]

Sources (no API keys):
  commons  Wikimedia Commons, only files whose licence is Public domain / CC0 / PDM
  met      The Metropolitan Museum of Art open access (isPublicDomain only): art, statues, objects
  nasa     NASA Image Library (NASA media is generally not copyrighted)
Queries default to the strongest nouns in the transcript (emphasised words first).

Writes <edit_dir>/media/{local,pd,cutouts}/, media/index.json and media/CREDITS.txt.
--cutout (default on) lifts the subject of each photo into a transparent PNG with scripts/cutout (Apple Vision).
--place writes the media into edl.json:
  cutout + matching spoken word -> 'object' cut-away (image-in-word title, drop/rise/spin, halftone on alternates)
  photo  + matching spoken word -> full-screen 'broll' (slow push)
  leftovers                     -> 'media' of the card-deck cut-aways (the cards under the live top card)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

UA = "dopemotion-edit/1.0 (local video editing tool)"
HERE = Path(__file__).resolve().parent
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff"}
VID_EXT = {".mp4", ".mov", ".m4v", ".webm"}
PD_WORDS = ("public domain", "cc0", "pdm", "no restrictions")

STOP = set("""a an the and or but so of to in on at for with by from as is are was were be been being am i you he she it we they
me him her us them my your his its our their this that these those there here what which who when where why how not no do does
did have has had just very really also too then than if because about into over under up down out off again all any both each
more most other some such only own same can will would should could may might must lets let's i'm you're it's that's we're
they're don't doesn't didn't can't won't gonna like um uh yeah okay well right get got go going thing things way people
something someone everyone everything anything nothing every always never even still much many lot lots time times""".split())


_last_call: dict[str, float] = {}


def get_json(url: str, timeout: float = 20, tries: int = 4):
    """Polite GET: at most ~1 request/s per host, backs off on 429 / 5xx."""
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(tries):
        wait = 1.1 - (time.time() - _last_call.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        _last_call[host] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(float(e.headers.get("Retry-After") or 2 ** (attempt + 1)))
                continue
            raise


def download(url: str, dest: Path, max_bytes: int = 12_000_000) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            ctype = r.headers.get("Content-Type", "")
            if not ctype.startswith("image/"):
                return False
            data = r.read(max_bytes + 1)
        if len(data) > max_bytes or len(data) < 10_000:
            return False
        dest.write_bytes(data)
        return image_size(dest) is not None
    except Exception as e:  # network errors are not fatal: try the next candidate
        print(f"    skip {url[:80]}: {e}", file=sys.stderr)
        return False


def image_size(p: Path):
    try:
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(p)], capture_output=True, text=True, timeout=30).stdout
        w = int(re.search(r"pixelWidth: (\d+)", out).group(1))
        h = int(re.search(r"pixelHeight: (\d+)", out).group(1))
        return w, h
    except Exception:
        return None


# ------------------------------------------------------------------ sources
def src_commons(q: str, n: int):
    url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=50"
           f"&gsrsearch={urllib.parse.quote(q + ' filetype:bitmap')}&prop=imageinfo&iiprop=url|extmetadata|size|mime&iiurlwidth=1600")
    pages = sorted(get_json(url).get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if not any(k in lic.lower() for k in PD_WORDS) or ii.get("mime") not in ("image/jpeg", "image/png") or ii.get("width", 0) < 900:
            continue
        artist = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()
        yield {"url": ii.get("thumburl") or ii["url"], "license": lic, "title": p["title"].replace("File:", ""),
               "creator": artist or "unknown", "page": ii.get("descriptionurl", ""), "source": "Wikimedia Commons"}


def src_met(q: str, n: int):
    ids = get_json(f"https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&isPublicDomain=true&q={urllib.parse.quote(q)}").get("objectIDs") or []
    for oid in ids[: n * 6]:
        try:
            o = get_json(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}")
        except Exception:
            continue
        if not o.get("isPublicDomain") or not (o.get("primaryImageSmall") or o.get("primaryImage")):
            continue
        yield {"url": o.get("primaryImageSmall") or o["primaryImage"], "license": "CC0 (Met Open Access)", "title": o.get("title", ""),
               "creator": o.get("artistDisplayName") or "The Met", "page": o.get("objectURL", ""), "source": "The Metropolitan Museum of Art"}
        time.sleep(0.15)


def src_nasa(q: str, n: int):
    items = get_json(f"https://images-api.nasa.gov/search?media_type=image&q={urllib.parse.quote(q)}").get("collection", {}).get("items", [])
    for it in items[: n * 4]:
        d = (it.get("data") or [{}])[0]
        nasa_id = d.get("nasa_id")
        if not nasa_id:
            continue
        try:
            assets = [a["href"] for a in get_json(f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nasa_id)}")["collection"]["items"]]
        except Exception:
            continue
        pick = next((a for a in assets if "~medium" in a), None) or next((a for a in assets if "~large" in a), None) or (assets[0] if assets else None)
        if pick:
            yield {"url": pick.replace("http://", "https://"), "license": "NASA media (public domain, not for endorsement)", "title": d.get("title", ""),
                   "creator": d.get("center") or "NASA", "page": f"https://images.nasa.gov/details/{nasa_id}", "source": "NASA Image Library"}


SOURCES = {"commons": src_commons, "met": src_met, "nasa": src_nasa}


# ------------------------------------------------------------------ helpers
def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "img"


def auto_queries(edl: dict, k: int) -> list[str]:
    scored: dict[str, float] = {}
    for g in edl["captions"]:
        for w in g["words"]:
            t = re.sub(r"[^a-z]", "", w["text"].lower())
            if len(t) < 4 or t in STOP or t.endswith("ly"):
                continue
            boost = 3.0 if (w.get("role") == "main" and g["style"] != "plain") else 1.0
            scored[t] = scored.get(t, 0) + boost + len(t) * 0.05
    return [w for w, _ in sorted(scored.items(), key=lambda kv: -kv[1])][:k]


def ensure_cutout_tool() -> Path | None:
    tool = HERE / "cutout"
    if not tool.exists() and (HERE / "cutout.swift").exists():
        subprocess.run(["swiftc", "-O", str(HERE / "cutout.swift"), "-o", str(tool)], check=False)
    return tool if tool.exists() else None


def make_cutout(tool: Path, src: Path, dest: Path) -> bool:
    jpg = src
    if src.suffix.lower() in (".heic", ".webp", ".tif", ".tiff"):
        jpg = dest.with_suffix(".src.jpg")
        subprocess.run(["sips", "-s", "format", "jpeg", str(src), "--out", str(jpg)], capture_output=True)
    r = subprocess.run([str(tool), str(jpg), str(dest)], capture_output=True, text=True, timeout=120)
    if jpg != src:
        jpg.unlink(missing_ok=True)
    if r.returncode != 0 or not dest.exists():
        return False
    a, b = image_size(src), image_size(dest)
    # a useful cutout is a real object, not a sliver or the whole frame
    return bool(a and b and 0.12 < (b[0] * b[1]) / (a[0] * a[1]) < 0.85)


# ------------------------------------------------------------------ placement
def place(d: Path, edl: dict, items: list[dict]) -> dict:
    dur = float(edl["duration"])
    busy = [(c["start"], c["end"]) for c in edl["cutaways"]]
    free = lambda s, e: s >= 0.8 and e <= dur - 1.2 and all(e <= b0 - 0.12 or s >= b1 + 0.12 for b0, b1 in busy)

    def fit(t: float, longest: float):
        """A free slot around a spoken word: as long as possible (down to 1.4 s), starting at most 0.8 s early."""
        for length in (longest, longest - 0.3, longest - 0.6, 1.4):
            for lead in (0.05, 0.4, 0.8):
                if free(t - lead, t - lead + length):
                    return round(t - lead, 3), round(t - lead + length, 3)
        return None

    words = [(re.sub(r"[^a-z]", "", w["text"].lower()), w["start"], w["text"]) for g in edl["captions"] for w in g["words"]]
    placed = {"object": 0, "broll": 0, "cards": 0}
    last_obj = -99.0
    k = 0
    leftovers = []
    for it in items:
        key = re.sub(r"[^a-z]", "", (it.get("query") or "").lower())[:5]
        hit = next(((t, raw, fit(t, 2.2)) for w, t, raw in words if key and w.startswith(key) and fit(t, 2.2)), None)
        if hit and it.get("cutout") and hit[0] - last_obj > 6:
            t, raw, (s0, e0) = hit
            word = re.sub(r"[^A-Za-z]", "", raw).lower()
            li = next((i for i, ch in enumerate(word) if ch in "oaeu" and 0 < i < len(word) - 1), None)
            c = {"type": "object", "start": s0, "end": e0, "src": it["cutout"],
                 "motion": ["drop", "rise", "spin"][k % 3], "halftone": k % 2 == 1, "transIn": ["wipe", "flash"][k % 2], "transOut": "cut"}
            if 3 <= len(word) <= 9 and li is not None:
                c.update(word=word, letterIndex=li)
            edl["cutaways"].append(c)
            busy.append((c["start"], c["end"]))
            last_obj, k = t, k + 1
            placed["object"] += 1
        elif hit and it["kind"] in ("photo", "video"):
            s0, e0 = hit[2]
            edl["cutaways"].append({"type": "broll", "start": s0, "end": min(e0, s0 + 2.0), "src": it["path"]})
            busy.append((s0, min(e0, s0 + 2.0)))
            placed["broll"] += 1
        elif it["kind"] == "photo":
            leftovers.append(it["path"])
    cards = [c for c in edl["cutaways"] if c["type"] == "cards"]
    for i, p in enumerate(leftovers):
        if not cards:
            break
        cards[i % len(cards)].setdefault("media", []).append(p)
        placed["cards"] += 1
    edl["cutaways"].sort(key=lambda c: c["start"])
    return placed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit_dir")
    ap.add_argument("--folder", action="append", default=[], help="folder of your own photos / clips (repeatable)")
    ap.add_argument("--pd", action="store_true", help="search public-domain sources")
    ap.add_argument("--queries", default="", help="comma-separated search terms (default: strongest nouns in the transcript)")
    ap.add_argument("--sources", default="commons,met,nasa")
    ap.add_argument("--per", type=int, default=2, help="images per query")
    ap.add_argument("--max-queries", type=int, default=6)
    ap.add_argument("--no-cutout", action="store_true")
    ap.add_argument("--place", action="store_true", help="write the media into edl.json")
    a = ap.parse_args()

    d = Path(a.edit_dir)
    edl = json.loads((d / "edl.json").read_text())
    mdir = d / "media"
    for sub in ("local", "pd", "cutouts"):
        (mdir / sub).mkdir(parents=True, exist_ok=True)
    items: list[dict] = []

    for folder in a.folder:
        for f in sorted(Path(folder).expanduser().iterdir()):
            ext = f.suffix.lower()
            if f.name.startswith(".") or ext not in IMG_EXT | VID_EXT:
                continue
            dest = mdir / "local" / (slug(f.stem) + ext)
            shutil.copy2(f, dest)
            items.append({"path": str(dest.relative_to(d)), "kind": "video" if ext in VID_EXT else "photo",
                          "query": re.sub(r"[_\-]+", " ", f.stem), "source": "your folder", "license": "yours", "credit": f.name})

    if a.pd:
        queries = [q.strip() for q in a.queries.split(",") if q.strip()] or auto_queries(edl, a.max_queries)
        srcs = [s for s in a.sources.split(",") if s in SOURCES]
        print(f"public-domain search: {queries} via {srcs}")
        seen: set = set()
        for q in queries:
            got = 0
            for s in srcs:
                if got >= a.per:
                    break
                try:
                    for cand in SOURCES[s](q, a.per):
                        if cand["url"] in seen or cand.get("page") in seen:
                            continue
                        seen.update({cand["url"], cand.get("page")})
                        dest = mdir / "pd" / f"{slug(q)}-{got + 1}.jpg"
                        if download(cand["url"], dest):
                            items.append({"path": str(dest.relative_to(d)), "kind": "photo", "query": q, **cand,
                                          "credit": f'"{cand["title"]}" by {cand["creator"]}, {cand["license"]}, {cand["source"]} ({cand["page"]})'})
                            got += 1
                            print(f"  {q}: {cand['source']}: {cand['title'][:60]}")
                            if got >= a.per:
                                break
                except Exception as e:
                    print(f"  {q}: {s} failed: {e}", file=sys.stderr)
            if got == 0:
                print(f"  {q}: nothing public-domain found")

    if not a.no_cutout:
        tool = ensure_cutout_tool()
        if tool:
            for it in items:
                if it["kind"] != "photo":
                    continue
                dest = mdir / "cutouts" / (Path(it["path"]).stem + ".png")
                if make_cutout(tool, d / it["path"], dest):
                    it["cutout"] = str(dest.relative_to(d))

    (mdir / "index.json").write_text(json.dumps(items, indent=1))
    credits = [it["credit"] for it in items if it.get("source") != "your folder"]
    (mdir / "CREDITS.txt").write_text("Public-domain media used in this edit (attribution not required, given as courtesy):\n" + "\n".join(f"- {c}" for c in credits) + "\n")
    summary = f"media: {len(items)} items ({sum(1 for i in items if i.get('cutout'))} with cutouts)"
    if a.place and items:
        placed = place(d, edl, items)
        (d / "edl.json").write_text(json.dumps(edl, indent=1))
        summary += f" | placed {placed}"
    print(summary)


if __name__ == "__main__":
    main()
