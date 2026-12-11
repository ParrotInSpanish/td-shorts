#!/bin/bash
# transcribe.sh VIDEO WORK   Word-timed transcript of the whole episode -> WORK/words.json, WORK/transcript.txt, WORK/audio.wav
# Parakeet (parakeet-mlx, about 2 min for an hour). Required.
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"; VIDEO="$1"; WORK="$2"
[ -f "$VIDEO" ] && [ -n "$WORK" ] || { echo "usage: transcribe.sh VIDEO WORK"; exit 1; }
mkdir -p "$WORK"
command -v parakeet-mlx >/dev/null || { echo "parakeet-mlx is required: python3 -m pip install parakeet-mlx (Apple Silicon)"; exit 1; }
ffmpeg -v error -y -i "$VIDEO" -vn -ac 1 -ar 16000 "$WORK/audio.wav"
parakeet-mlx "$WORK/audio.wav" --model mlx-community/parakeet-tdt-0.6b-v3 --output-format json --output-dir "$WORK/parakeet"
python3 -I "$HERE/scripts/pk2words.py" "$WORK/parakeet/audio.json" "$WORK"
