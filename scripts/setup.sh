#!/bin/bash
# setup.sh [--check]   Get this Mac ready for the td-shorts skill. Safe to run again. --check only reports.
# It installs one thing: the bundled Remotion engine's own node packages (npm ci inside lt/engine, about 1.7 GB),
# and only when no LifeAndTeachings skill with an installed engine is on this Mac. Everything else it only checks,
# and prints the command that fixes what is missing.
HERE="$(cd "$(dirname "$0")/.." && pwd)"; CHECK=0; [ "$1" = "--check" ] && CHECK=1; MISS=0
ok() { echo "  ok       $1"; }; no() { echo "  MISSING  $1"; echo "           fix: $2"; MISS=$((MISS+1)); }; opt() { echo "  optional $1"; echo "           $2"; }
echo "td-shorts setup ($HERE)"
[ "$(uname)" = "Darwin" ] && ok "macOS" || no "macOS (face tracking uses Apple Vision; the scripts were only run on a Mac)" "use a Mac"
for t in ffmpeg ffprobe node npm python3; do command -v $t >/dev/null && ok "$t" || no "$t" "brew install ${t/ffprobe/ffmpeg}"; done
command -v node >/dev/null && { [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ] && ok "node 18 or newer" || no "node 18 or newer" "brew upgrade node"; }
for m in numpy PIL soundfile; do python3 -c "import $m" 2>/dev/null && ok "python: $m" || no "python: $m" "python3 -m pip install ${m/PIL/Pillow}"; done
command -v whisper >/dev/null && ok "whisper (per-clip transcript)" || no "whisper" "python3 -m pip install openai-whisper"
command -v parakeet-mlx >/dev/null && ok "parakeet-mlx (whole-episode transcript)" || opt "parakeet-mlx not found" "whisper is used instead (slower); to add it: python3 -m pip install parakeet-mlx (Apple Silicon)"
command -v swiftc >/dev/null && ok "swiftc (face tracking)" || no "swiftc (the vertical crop follows the host's face)" "xcode-select --install"
if [ -d "$HERE/lt/engine/node_modules/remotion" ]; then ok "engine packages (bundled engine)"
elif [ -z "$TD_SHORTS_FORCE_BUNDLED" ] && [ -d "$HOME/.claude/skills/LifeAndTeachings/engine/node_modules/remotion" ]; then ok "engine: using the LifeAndTeachings skill's installed engine"
elif [ $CHECK -eq 1 ]; then no "engine packages" "bash $HERE/scripts/setup.sh"
else echo "  installing the engine's packages (a few minutes)…"; (cd "$HERE/lt/engine" && npm ci --no-audit --no-fund >/dev/null 2>&1) && ok "engine packages installed" || no "engine packages" "cd $HERE/lt/engine && npm ci"
  [ -d "$HERE/lt/engine/node_modules/remotion" ] && { (cd "$HERE/lt/engine" && npx remotion browser ensure >/dev/null 2>&1) && ok "Remotion's browser" || opt "Remotion's browser not fetched" "it downloads on the first render"; }
fi
mkdir -p ~/.config/td-shorts && chmod 700 ~/.config/td-shorts
if [ -n "$GEMINI_API_KEY" ] || grep -q '^GEMINI_API_KEY=.' ~/.config/td-shorts/.env 2>/dev/null || grep -q '^GEMINI_API_KEY=.' ~/.config/kod-vods/.env 2>/dev/null; then ok "Gemini API key (drawings without the Flow MCP)"
else opt "no Gemini API key" 'only needed for drawings when the Flow MCP is not connected (about $0.035 each, capped at $1 a run): read -s "k?Gemini API key: " && echo "GEMINI_API_KEY=$k" > ~/.config/td-shorts/.env && chmod 600 ~/.config/td-shorts/.env'; fi
MDIR="${TD_SHORTS_MUSIC:-$HOME/.config/td-shorts/music}"; [ -d "$MDIR" ] || MDIR="$HOME/Downloads/EN113_OBSIDIAN _ Trailer Tension (All main versions)"
NM=$(ls "$MDIR" 2>/dev/null | grep -ciE '\.(mp3|wav|m4a|aiff?|flac)$')
if [ "$NM" -gt 0 ]; then ok "music folder ($NM tracks in $MDIR)"
else no "music (the OBSIDIAN album, licensed, not in this repo)" "see MUSIC.md: download the Drive folder into ~/.config/td-shorts/music"; fi
F="$(system_profiler SPFontsDataType 2>/dev/null)"
echo "$F" | grep -qi "Tablet Gothic Narrow" && ok "font: Tablet Gothic Narrow" || no "font: Tablet Gothic Narrow (captions and boards fall back to Inter Tight without it)" "activate it in Adobe Fonts (fonts.adobe.com)"
echo "$F" | grep -qi "Abril Text" && ok "font: Abril Text" || no "font: Abril Text (serif lines fall back to Instrument Serif without it)" "activate it in Adobe Fonts (fonts.adobe.com)"
[ $MISS -eq 0 ] && echo "ready." || echo "$MISS thing(s) missing: see the fix lines above."
exit 0
