# td-shorts

A Claude Code skill. A full Trumpet Daily episode becomes vertical 9:16 shorts (55-90 s) in the Trumpet Daily campaign look:

- crimson palette, ember-noir grade, Tablet Gothic captions with accented words
- the crop follows the host's face; the lower third is hidden without losing headroom
- connected paper boards with black brush-ink drawings, quote lines, stats, lists and scripture cards
- played news clips shown whole in a window with a source credit
- dark trailer music under the voice, under 30% talking head

Claude transcribes the episode, proposes clips with their hooks, and after your pick cuts, storyboards, checks and renders them.

## Install on any Mac

```bash
git clone https://github.com/ParrotInSpanish/td-shorts.git ~/.claude/skills/td-shorts
```

```bash
bash ~/.claude/skills/td-shorts/scripts/setup.sh
```

`setup.sh` installs the bundled engine's node packages (about 1.7 GB, a few minutes) unless the LifeAndTeachings skill's engine is already installed on that Mac, and checks everything else, printing the command that fixes whatever is missing. It is safe to run again; `--check` only reports.

Then start a new Claude Code session, drop in an episode and ask for "TD shorts", or type `/td-shorts`.

To update later:

```bash
git -C ~/.claude/skills/td-shorts pull
```

## What it needs

The repo carries its own Remotion engine and helper scripts (`lt/`), so no other skill has to be installed. `setup.sh` checks for the rest:

- macOS with the Xcode command line tools (`swiftc`, for face tracking), `ffmpeg` / `ffprobe`, Node 18 or newer, Python 3 with `numpy`, `Pillow` and `soundfile`, and `parakeet-mlx` (`pip install parakeet-mlx`, Apple Silicon) for every transcript: the whole episode (about 2 minutes for an hour) and each clip.
- **Drawings**: the Flow MCP if it is connected (free), else the Higgsfield MCP (about 1 credit a drawing). With neither, a Gemini API key saved by you as one line `GEMINI_API_KEY=...` in `~/.config/td-shorts/.env` (about $0.035 a drawing, capped at $1 a run). The key is never stored in this repo.
- **Music**: the OBSIDIAN album in `~/.config/td-shorts/music`. It is licensed, so it is not in this repo: see [MUSIC.md](MUSIC.md).
- **Fonts**: Tablet Gothic Narrow and Abril Text, activated in Adobe Fonts. Without them the engine falls back to Inter Tight and Instrument Serif, and the look changes.

## Files

- `SKILL.md`: the instructions Claude follows
- `scripts/transcribe.sh`, `prep.py`, `td_common.py`, `draw.py`, `mkstills.py`, `render.sh`: transcript, per-clip prep, storyboard helpers, drawings, check stills, render
- `scripts/setup.sh`: one-time check and install
- `lt/`: the bundled Remotion engine and helper scripts
- `assets/`: the grade, the bottom fade, the drawing style reference and style block
- `examples/`: two finished storyboards

## State

Packaged on 2026-12-08 from the scripts that made the GTA 6 clips (2026-11-18/19) and the eleven "In Jensen We Trust" clips (2026-11-24).

Run from this packaged copy on 2026-12-08, on a 24 s test clip: `prep.py` (boxed layout found, lower third hidden, plan, face track, graded footage), a storyboard through `td_common.py` (hook, ink drawing from `drawings/`, quote board, stat, credit, music from the album) and `mkstills.py`. The same chain also ran from a fresh clone of this repo using only the bundled engine (`setup.sh` installed it). Not yet run from this copy: `transcribe.sh` on a whole episode, `draw.py`, `x.wide` / `x.cover` / `footage_window` / `x.logo`, and a full `render.sh` render. No full clip set has been made with the packaged scripts yet.
