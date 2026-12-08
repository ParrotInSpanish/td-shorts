#!/bin/bash
# transcribe.sh VIDEO WORK   Word-timed transcript of the whole episode -> WORK/words.json, WORK/transcript.txt, WORK/audio.wav
# Parakeet (parakeet-mlx, about 2 min for an hour) when it is installed, otherwise whisper in 4 chunks (about 15 min).
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"; VIDEO="$1"; WORK="$2"
[ -f "$VIDEO" ] && [ -n "$WORK" ] || { echo "usage: transcribe.sh VIDEO WORK"; exit 1; }
mkdir -p "$WORK"
if command -v parakeet-mlx >/dev/null; then
  ffmpeg -v error -y -i "$VIDEO" -vn -ac 1 -ar 16000 "$WORK/audio.wav"
  parakeet-mlx "$WORK/audio.wav" --model mlx-community/parakeet-tdt-0.6b-v3 --output-format json --output-dir "$WORK/parakeet"
  python3 -I "$HERE/scripts/pk2words.py" "$WORK/parakeet/audio.json" "$WORK"
else
  echo "parakeet-mlx not found: using whisper (slower)"
  python3 -I "$HERE/lt/scripts/transcribe.py" "$VIDEO" "$WORK"
fi
