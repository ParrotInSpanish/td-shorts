#!/usr/bin/env bash
# DopeMotion edit: drop a talking-head video in, get a styled edit out.
#
#   lifeandteachings.sh <video> [--palette ember|cobalt|lime|sepia|mono] [--aspect 9:16|16:9|1:1|4:5]
#                 [--broll <folder>] [--plan-only] [--render-only] [--out <file.mp4>] [planner flags...]
#                 [--music "<prompt>"] [--music-bpm N] [--music-seed N] [--new-music] [--no-music]
#                 [--sfx-db N] [--music-db N] [--music-below 15] [--duck-db N] [--text-clicks group|word|off] [--no-sfx] [--no-sound] [--no-check]
#                 [--anim-slow 1.6]   (planner: >1 = slower animations)
#                 [--track-face]      (wide source -> vertical: crop follows the face, Apple Vision)
#                 [--photos <folder>]... [--pd] [--pd-queries "a, b"] [--pd-sources commons,met,nasa] [--no-cutout]
#                     photos from your folder(s) and/or public-domain sources, lifted into cutouts (Apple Vision)
#                     and placed as object / b-roll / card media on the matching spoken words (scripts/media.py)
#
#   --plan-only    prep + transcribe + plan + music bed, don't render (so the edl can be refined first)
#   --render-only  skip prep/plan: rebuild the sound mix from the current edl, render, check
#   sound: music bed from Audio Studio MCP (Stable Audio 3), effects + mix from earshot's launch kit,
#          after render `earshot critique` checks the soundtrack (report: <edit>/critique.json)
set -euo pipefail

SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENGINE="${LT_ENGINE:-$SKILL/engine}"   # td-shorts prep.py passes a LifeAndTeachings engine here when the bundled one has no packages

[ $# -ge 1 ] || { sed -n '2,10p' "$0"; exit 1; }
IN="$1"; shift
[ -f "$IN" ] || { echo "no such file: $IN" >&2; exit 1; }
IN="$(cd "$(dirname "$IN")" && pwd)/$(basename "$IN")"

TRACK_FACE=1; PLAN_ONLY=0; RENDER_ONLY=0; BROLL=""; OUT=""; PASS=()
MUSIC_ARGS=(); SOUND_ARGS=(); NO_SOUND=0; NO_MUSIC=0; NO_CHECK=0; MEDIA_ARGS=(); WANT_MEDIA=0
STUDIO_PY="${AUDIO_STUDIO_DIR:-$HOME/mcp-servers/audio-studio-mcp}/.venv/bin/python"
EARSHOT_PY="$(head -1 "$HOME/.local/bin/earshot" 2>/dev/null | cut -c3- || true)"
while [ $# -gt 0 ]; do
  case "$1" in
    --music) MUSIC_ARGS+=(--prompt "$2"); shift ;;
    --music-bpm) MUSIC_ARGS+=(--bpm "$2"); shift ;;
    --music-seed) MUSIC_ARGS+=(--seed "$2"); shift ;;
    --new-music) MUSIC_ARGS+=(--force) ;;
    --no-music) NO_MUSIC=1; SOUND_ARGS+=(--no-music) ;;
    --sfx-db|--music-db|--music-below|--duck-db|--text-clicks|--click-gap) SOUND_ARGS+=("$1" "$2"); shift ;;
    --no-sfx) SOUND_ARGS+=(--no-sfx); PASS+=(--no-sfx) ;;
    --no-sound) NO_SOUND=1 ;;
    --no-check) NO_CHECK=1 ;;
    --photos) MEDIA_ARGS+=(--folder "$2"); WANT_MEDIA=1; shift ;;
    --pd) MEDIA_ARGS+=(--pd); WANT_MEDIA=1 ;;
    --pd-queries) MEDIA_ARGS+=(--queries "$2"); shift ;;
    --pd-sources) MEDIA_ARGS+=(--sources "$2"); shift ;;
    --no-cutout) MEDIA_ARGS+=(--no-cutout) ;;
    --track-face) TRACK_FACE=1 ;;
    --plan-only) PLAN_ONLY=1 ;;
    --render-only) RENDER_ONLY=1 ;;
    --broll) BROLL="$2"; shift ;;
    --out) OUT="$2"; shift ;;
    *) PASS+=("$1") ;;
  esac
  shift
done

NAME="$(basename "${IN%.*}")"
SLUG="$(echo "$NAME" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g' | cut -c1-40)"
[ -n "$SLUG" ] || SLUG="edit"
DIR="$ENGINE/public/edits/$SLUG"
[ -n "$OUT" ] || OUT="$(dirname "$IN")/${NAME}_lifeandteachings.mp4"
if [ ! -w "$(dirname "$OUT")" ]; then mkdir -p "$HOME/Movies/LifeAndTeachings"; OUT="$HOME/Movies/LifeAndTeachings/${NAME}_lifeandteachings.mp4"; fi

if [ $RENDER_ONLY -eq 0 ]; then
  mkdir -p "$DIR"
  echo "▸ [1/4] normalising video → $DIR"
  # strip baked-in letterbox / pillarbox bars
  CROP="$(ffmpeg -hide_banner -ss 1 -i "$IN" -t 6 -vf "fps=2,cropdetect=limit=24:round=2:reset=0" -an -f null - 2>&1 | grep -o 'crop=[0-9:]*' | tail -1 || true)"
  IFS=x read -r IW IH < <(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$IN")
  CF=""
  if [ -n "$CROP" ]; then
    CW="$(echo "$CROP" | cut -d= -f2 | cut -d: -f1)"; CH="$(echo "$CROP" | cut -d: -f2)"
    if [ "$CW" -gt 0 ] && [ "$CH" -gt 0 ] && { [ $((CH * 100)) -lt $((IH * 96)) ] || [ $((CW * 100)) -lt $((IW * 96)) ]; } && [ $((CH * 100)) -gt $((IH * 50)) ]; then
      CF="$CROP,"; echo "  removing bars: $CROP (from ${IW}x${IH})"
    fi
  fi
  # a voice recorded on one channel only (LT2631: microphone on the left, right silent) goes on both channels
  PANAF=""
  LV="$(ffmpeg -hide_banner -t 120 -i "$IN" -map 0:a:0 -af astats=measure_perchannel=RMS_level:measure_overall=none -f null - 2>&1 | grep -o 'RMS level dB: [-0-9.inf]*' | awk '{print $4}' | tr '\n' ' ')"
  PANAF="$(echo "$LV" | awk '{l=($1=="-inf")?-200:$1; r=($2=="-inf")?-200:$2; if (NF==2 && r<l-30) print "-af pan=stereo|c0=c0|c1=c0"; else if (NF==2 && l<r-30) print "-af pan=stereo|c0=c1|c1=c1"}')"
  [ -n "$PANAF" ] && echo "  one audio channel is silent: putting the voice on both ($PANAF)"
  ffmpeg -v error -y -i "$IN" $PANAF \
    -vf "${CF}fps=30,scale='if(gte(iw,ih),min(1920,iw),-2)':'if(gte(iw,ih),-2,min(1920,ih))',format=yuv420p" \
    -c:v libx264 -preset veryfast -crf 17 -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$DIR/video.mp4"
  ffprobe -v error -select_streams v:0 -show_entries stream=width,height -show_entries format=duration -of json "$DIR/video.mp4" \
    | python3 -I -c 'import json,sys; j=json.load(sys.stdin); s=j["streams"][0]; print(json.dumps({"width":s["width"],"height":s["height"],"duration":float(j["format"]["duration"])}))' > "$DIR/probe.json"

  if [ -n "$BROLL" ] && [ -d "$BROLL" ]; then
    mkdir -p "$DIR/broll"
    find "$BROLL" -maxdepth 1 -type f \( -iname '*.mp4' -o -iname '*.mov' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \) -exec cp {} "$DIR/broll/" \;
  fi

  if [ ! -f "$DIR/transcript.json" ] || [ "$DIR/video.mp4" -nt "$DIR/transcript.json" ]; then
    command -v parakeet-mlx >/dev/null || { echo "parakeet-mlx is required: python3 -m pip install parakeet-mlx" >&2; exit 1; }
    echo "▸ [2/4] transcribing with Parakeet (word timestamps)…"
    TMP="$(mktemp -d)"
    ffmpeg -v error -y -i "$DIR/video.mp4" -vn -ac 1 -ar 16000 "$TMP/audio.wav"
    parakeet-mlx "$TMP/audio.wav" --model mlx-community/parakeet-tdt-0.6b-v3 --output-format json --output-dir "$TMP" >/dev/null 2>&1
    python3 -I "$SKILL/scripts/pk2whisper.py" "$TMP/audio.json" "$DIR/transcript.json" >/dev/null; rm -rf "$TMP"
    rm -f "$DIR/transcript.whisper.json"   # retime.py keeps its own copy of the fresh transcript (the file name is historical)
  else
    echo "▸ [2/4] transcript cached"
  fi

  # the hook's end and the joins between ranges go in first: retime.py needs them to split the speech at hard cuts
  [ -f "${IN%.*}.hook.json" ] && cp "${IN%.*}.hook.json" "$DIR/hook.json"
  [ -f "${IN%.*}.joins.json" ] && cp "${IN%.*}.joins.json" "$DIR/joins.json"
  echo "▸ [2b] re-timing words to the audio"
  python3 -I "$SKILL/scripts/retime.py" "$DIR"

  echo "▸ [3/4] planning edit"
  python3 -I "$SKILL/scripts/plan.py" "$DIR" ${PASS[@]+"${PASS[@]}"}
  rm -f "$DIR/edl.plan.json"   # a fresh plan: the storyboard script must start from it, not from the old one
  if [ $TRACK_FACE -eq 1 ]; then echo "▸ [3a] face track (crop follows the face)"; python3 -I "$SKILL/scripts/facetrack.py" "$DIR" || echo "  (face track skipped)"; fi
  if [ $WANT_MEDIA -eq 1 ]; then
    echo "▸ [3c] photos (folder / public domain) → cutouts → placement"
    python3 -I "$SKILL/scripts/media.py" "$DIR" --place ${MEDIA_ARGS[@]+"${MEDIA_ARGS[@]}"} || echo "  ! media step failed; continuing without it" >&2
  fi

  if [ $NO_SOUND -eq 0 ] && [ $NO_MUSIC -eq 0 ]; then
    if [ -x "$STUDIO_PY" ]; then
      echo "▸ [3b] music bed (Audio Studio MCP / Stable Audio 3)…"
      "$STUDIO_PY" -I "$SKILL/scripts/music.py" "$DIR" ${MUSIC_ARGS[@]+"${MUSIC_ARGS[@]}"} \
        || echo "  ! music generation failed; continuing without a bed" >&2
    else
      echo "  (Audio Studio MCP not found at $STUDIO_PY: no music bed)"
    fi
  fi
fi

# register every edit as a Studio composition
python3 -I - "$ENGINE" <<'PY'
import os, sys, json
eng = sys.argv[1]; root = os.path.join(eng, "public", "edits")
slugs = sorted((d for d in os.listdir(root) if os.path.isfile(os.path.join(root, d, "edl.json"))), key=lambda d: os.path.getmtime(os.path.join(root, d, "edl.json")))
open(os.path.join(eng, "src", "edits.generated.ts"), "w").write("export const EDITS: string[] = " + json.dumps(slugs) + ";\n")
PY

[ $PLAN_ONLY -eq 1 ] && { echo "✔ planned: $DIR/edl.json  (composition: edit-$SLUG)"; exit 0; }

if [ $NO_SOUND -eq 0 ] && [ -x "$EARSHOT_PY" ]; then
  echo "▸ [4a] sound design (earshot launch kit) + mix"
  "$EARSHOT_PY" -I "$SKILL/scripts/sound.py" "$DIR" ${SOUND_ARGS[@]+"${SOUND_ARGS[@]}"}
elif [ $NO_SOUND -eq 0 ]; then
  echo "▸ [4a] music mix (earshot not installed: built-in synth SFX on top)"
  python3 "$SKILL/scripts/sound.py" "$DIR" --no-sfx ${SOUND_ARGS[@]+"${SOUND_ARGS[@]}"} || echo "  ! music mix failed: no music bed in this render" >&2
fi
if [ $NO_SOUND -eq 1 ] && [ -f "$DIR/edl.json" ]; then
  python3 -I -c 'import json,sys; p=sys.argv[1]; e=json.load(open(p)); e.pop("audioMix",None); e.pop("voiceTrack",None); json.dump(e,open(p,"w"),indent=1)' "$DIR/edl.json"
fi

echo "▸ [4d] audio cut check (no word cut off, no skip at a zoom change)"
python3 "$SKILL/scripts/cutcheck.py" "$DIR" | head -1 || true

echo "▸ [4c] text cut-off check"
python3 "$SKILL/scripts/textcheck.py" "$DIR" || echo "  ! textcheck found text or drawings cut off (see above): fix the storyboard and render again" >&2

echo "▸ [4/4] rendering → $OUT"
cd "$ENGINE"
npx remotion render src/index.ts "edit-$SLUG" "$OUT" --codec h264 --crf 18 --audio-bitrate 256k --timeout ${REMOTION_TIMEOUT:-30000} --log error
echo "✔ rendered: $OUT"

if [ $NO_SOUND -eq 0 ]; then
  echo "▸ [4b] mastering to -14 LUFS / -1 dBTP (two-pass loudnorm)"
  M="$(ffmpeg -hide_banner -i "$OUT" -vn -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')"
  LN="$(echo "$M" | python3 -I -c 'import json,sys; m=json.load(sys.stdin); print("loudnorm=I=-14:TP=-1:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true" % (m["input_i"],m["input_tp"],m["input_lra"],m["input_thresh"],m["target_offset"]))')"
  ffmpeg -v error -y -i "$OUT" -c:v copy -af "$LN" -ar 48000 -c:a aac -b:a 256k -movflags +faststart "${OUT%.mp4}.master.mp4" && mv "${OUT%.mp4}.master.mp4" "$OUT"
fi

if [ $NO_CHECK -eq 0 ] && [ -x "$HOME/.local/bin/earshot" ]; then
  echo "▸ [5] listening check (earshot critique)"
  "$HOME/.local/bin/earshot" critique "$OUT" --out "$DIR/critique.json" 2>/dev/null | sed -n '1,14p' || echo "  ! critique failed" >&2
fi
echo "✔ done: $OUT"
