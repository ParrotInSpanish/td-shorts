#!/bin/zsh
# render.sh WORK [name ...]   (TD_ASPECT=16:9: the clips in WORK/wide, for the td-vod intro)   Sound mix, cut and text checks, render -> WORK/final/<name>_v1.mp4  (V=v2 for a new version)
# Renders every clip in WORK/vertical when no name is given, one after another (about 5 min each). For more than one
# clip run it detached so a session restart does not kill it:
#   nohup ~/.claude/skills/td-shorts/scripts/render.sh WORK > WORK/final/queue.log 2>&1 &
HERE="$(cd "$(dirname "$0")/.." && pwd)"; WORK="${1:A}"; shift
LT="${TD_SHORTS_LT:-$HERE/lt}"; [ -d "$LT/engine/node_modules" ] || LT="$HOME/.claude/skills/LifeAndTeachings"
[ -d "$LT/engine/node_modules" ] || { echo "the engine is not installed: run scripts/setup.sh"; exit 1; }
[ "$TD_ASPECT" = 16:9 ] && CLIPDIR=wide || CLIPDIR=vertical
cd "$WORK/$CLIPDIR" || exit 1; mkdir -p "$WORK/final"; V=${V:-v1}
# TD_LOOK=teachings: the L&T guide's sound (a quiet click per caption word, whooshes on the big changes); TD: no effects
if [ "$TD_LOOK" = teachings ]; then SND=(--text-clicks word --music-db -10); else SND=(--no-sfx --text-clicks off --music-db -8); fi
for N in ${@:-$(ls *.mp4 | sed 's/\.mp4$//')}; do
  echo "=== $N $(date +%T)"
  "$LT/scripts/lifeandteachings.sh" "$N.mp4" --render-only "${SND[@]}" --out "$WORK/final/${N}_$V.mp4" > "$WORK/final/render-$N.log" 2>&1
  grep -E "cuts:|textcheck|VERDICT|! " "$WORK/final/render-$N.log" | cut -c1-170
  ls -la "$WORK/final/${N}_$V.mp4" 2>/dev/null | awk '{print $5, $9}'
done
echo "ALL DONE $(date +%T)"
