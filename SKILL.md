---
name: td-shorts
description: Turn a full Trumpet Daily episode (or another one-host talk show) into vertical 9:16 shorts of 55-90 s in the Trumpet Daily campaign look - crimson palette, ember-noir grade, Tablet Gothic captions with accented words, face-tracked crop, connected paper boards with black brush-ink drawings, quote and scripture cards, source-credited news clips in a window, dark trailer music, under 30% talking head. Transcribes with Parakeet, proposes the clips with their hooks for the user to pick, cuts, storyboards and renders them in Remotion with a bundled engine. Use when the user drops a Trumpet Daily episode and asks for "shorts", "TD shorts", "reels", "vertical clips", "clips like the GTA / Jensen ones", "td-shorts" or "/td-shorts", or asks to re-time, re-draw or re-render one of those clips. For 16:9 one-subject videos use td-vod instead.
---

# td-shorts

Vertical clips from a Trumpet Daily episode in the look set on the GTA 6 campaign (2026-11-18) and kept for other
episodes ("In Jensen We Trust", 2026-11-24). Everything the skill needs is in this folder:

- `scripts/setup.sh`: one-time check and install on a new Mac (`--check` only reports)
- `scripts/transcribe.sh`: whole-episode transcript (Parakeet, required)
- `scripts/prep.py`: per clip: hide the lower third, fit boxed layouts, plan, face track, bake the grade
- `scripts/td_common.py`: `start()`, `done()`, `inks()`, `footage_window()`, `x.wide()`, `x.credit()`, `x.logo()`, music
- `scripts/draw.py`: brush-ink drawings with the Gemini API (only where neither the Flow nor the Higgsfield MCP is connected)
- `scripts/mkstills.py`: check stills and a contact sheet per clip
- `scripts/render.sh`: mix, checks and render to `WORK/final/`
- `lt/`: the bundled Remotion engine and its helper scripts (`cut_clips.py`, `edl_tools.py`, `lifeandteachings.sh`, checks)
- `assets/`: the grade, the bottom fade, the drawing style reference and style block
- `examples/`: two finished storyboards to copy from

On a Mac that also has the LifeAndTeachings skill, the scripts use that engine when the bundled one has no packages
installed, so nothing is installed twice. `TD_SHORTS_LT` forces a path.

First use on a Mac: `bash ~/.claude/skills/td-shorts/scripts/setup.sh`, then fix what it lists as MISSING.

## House rules

1. **Never picture Christ, the cross or anything like it** (figure, silhouette, hand, halo, crucifix, cross shapes,
   steeples). Scenes may run while he speaks about Christ; they show something else. `safe_text()` rejects such words
   in drawing names and prompts; still look at every drawing. Only a deliberate cross is out: accidental cross-like
   shapes (window panes, crossed shadows) are fine (the user, 2026-12-08).
2. **No nudity, sexualized content or beatings** in any b-roll. Look at the frames of every outside clip you place,
   not just a description of it, and pass known bad ranges as `exclude=[(a, b)]`. Never land a clip on sexual words.
3. **Under about 30% talking head** (`save()` prints the share; target 15-32%). Fill the rest with connected boards,
   not isolated cut-aways.
4. **The opening is a hook on the talking head**, 3-8 s, the speaker's own words, cut to the very front.
5. **Type:** Tablet Gothic Narrow (its weights) and Abril Text only. Never a box or bar behind words. Text is never
   cut off in space or in time and never shows before it is spoken.
6. **Other outlets' footage and audio:** keep it to half or less of its stretch and keep a source credit on screen the
   whole time it plays (`x.credit("Source: Fox News", a, b)`). "Too much other report, not enough us."
7. **Captions:** fix what the transcriber misheard before storyboarding. Capitalize Earth. Parakeet writes "Wong" for
   Huang and "Zhi" for Xi; split hyphenated words ("eye -popping"): join them with `x.fix`.
8. **Change only the clips the user names.** A note on one clip is not a note on the others: offer, don't apply.
9. **One pilot clip first** on a new episode or a new kind of b-roll, then the rest. Stills before renders; render
   only when the user says so.
10. **Sound:** quiet word clicks on the talking head, one click per big accented text in boards, music about 8 dB
    under the voice. Music is dark and solemn trailer tension, never hip hop, never light.

## Workflow

`WORK` is one folder per episode, next to the video or in `~/Downloads/td-work/<episode>/`. It holds everything:
`words.json`, `transcript.txt`, `clip-options.md`, `clips.json`, `clips/`, `vertical/`, `layout.json`,
`drawings.json`, `drawings/`, `boards/`, `stills/`, `final/`.

1. **Transcribe the episode** (about 2 min with Parakeet):
   ```bash
   ~/.claude/skills/td-shorts/scripts/transcribe.sh "<video>" "<WORK>"
   ```
   Parakeet stretches a sentence's last word over the pause after it, gives some words zero length, and can drop a
   line or phone audio. Never trust a sentence-final word end as a cut point; re-run a short snippet to fill a gap.

2. **Map the episode, then propose clips. Edit nothing yet.** Read `transcript.txt` end to end. Note where other
   voices play (news montage, played clips, guests) and where the host is boxed beside a panel. Propose 8-12 options
   in `WORK/clip-options.md`, each 55-90 s, a complete thought with a hook, a turn and a landing; a clip may join two
   to four ranges. For each: title, length, source ranges (`mm:ss-mm:ss`), the hook line, the closing line, two
   sentences on why it works, and which outside footage it contains. Propose topics from the transcript; no picture
   sheets before the user picks. Ask the user to pick and wait.

3. **Cut the picked clips.** Write `WORK/clips.json`
   (`[{"name": "01-short-title", "hook": [s, e], "ranges": [[s, e], ...]}]`, source seconds; names in lower case with
   dashes, 40 characters at most, since the name becomes the edit slug) and run:
   ```bash
   python3 -I ~/.claude/skills/td-shorts/lt/scripts/cut_clips.py "<video>" "<WORK>/words.json" "<WORK>/clips.json" "<WORK>/clips"
   ```
   Check each clip's hook, first words and last words by re-transcribing a few seconds at each end. A word given zero
   length is lost at a cut: fix its times in `words.json` (keep a backup) and re-cut.

4. **Prep** (about 1-2 min per clip):
   ```bash
   python3 -I ~/.claude/skills/td-shorts/scripts/prep.py "<WORK>"
   ```
   It writes `WORK/vertical/<name>.mp4`, the edit folder `lt/engine/public/edits/<name>/` and `WORK/layout.json`.
   The lower-third position and the box positions are The Trumpet Daily's 2026 layout: pull one frame of each layout
   from a new episode and check them (`--host`, `--montage`, `--no-lower-third`, `--no-boxed`). A guest's full-frame
   clip in a blue studio is classified as the host box: cover that stretch with a cut-away. After any re-cut, run
   prep again and then the storyboard again.

5. **Drawings.** List what each clip needs: three to five per clip, each an object, place or everyday metaphor from
   the line it sits on, drawn in context, generic figures only, never a real person's likeness.
   - With the Flow MCP connected (free): `flow_agent_images` in batches, or `flow_generate` for exact wording, with
     `assets/ink-style.jpeg` as the style reference and the text of `assets/ink-style.txt` appended to every prompt.
     Download the results and write `WORK/ink-map.json` (`{"name": "/path/to/file.jpeg"}`). If the agent's collecting
     step fails, fetch the images by title with `flow_download`.
   - With the Higgsfield MCP connected and no Flow (about 1 credit a drawing): upload `assets/ink-style.jpeg` once
     (`media_upload`, curl PUT to its `upload_url`, `media_confirm` type image) and keep its media id. Then
     `generate_image_batch` with one item per drawing: model `auto` (GPT Image 2.6), aspect `1:1`, resolution `1k`,
     quality `medium`, `medias: [{"value": "<style id>", "role": "image_references"}]`, and the prompt = the subject
     plus the text of `assets/ink-style.txt`. Wait with `jobs_wait`, then curl each result URL to
     `WORK/drawings/<name>.png` (`inks()` finds them there). Say the credit total before a batch of more than ten.
     Never pass a photo of a person as the reference.
   - With neither: write `WORK/drawings.json` (`[{"name": "empty_chair", "prompt": "..."}]`) and run
     `python3 -I ~/.claude/skills/td-shorts/scripts/draw.py "<WORK>/drawings.json"` (Gemini API, about $0.035 a
     drawing, hard cap $1 per run folder; it needs the user's key, see setup).
   Look at every drawing: on style, whole limbs, nothing cross-like, nothing grotesque. Names use underscores in
   `inks()` and dashes in `I()`.

6. **Storyboard by hand**, one re-runnable script per clip in `WORK/boards/board_<name>.py` (start from
   `examples/`). Print the captions first (`caps(x, SLUG)`), then lay boards across the clip:
   ```python
   import sys, os
   sys.path.insert(0, os.path.expanduser("~/.claude/skills/td-shorts/scripts"))
   from td_common import *
   SLUG = "01-short-title"
   inks(SLUG, "empty_chair", "ledger")
   x = start(SLUG)
   O, I, Q, CH, L, _B, ST, board = x.kit()
   t0, t1 = x.t0, x.t1
   x.fix("Wong", "Huang")
   x.hook("last words of the hook"); H1 = x.e["hookEnd"]
   x.regroup("key phrase"); x.emph("key phrase", "accent")          # an accented talking-head word every 2.5-4 s
   A = t0("first words of a passage", H1)
   board([(A - 0.08, I("empty-chair")),
          (t0("next line", A) - 0.08, Q(("a quieter line", "serif", "spoken words"), ("THE BIG LINE", "big", "spoken words"))),
          (t0("number line", A) - 0.1, ST("made his return after", "11 DAYS"))], t1("end of passage", A) + 0.1)
   done(x, SLUG, track=4)
   ```
   - Scenes: `I(name)` ink drawing (key phrases over it come from `x.emph(phrase, "emph", after)`), `Q(...)` quote
     lines (`"small" | "serif" | "big" | "accent"`, each tied to the spoken words that reveal it), `L(title, items)`
     list of one-to-four-word items, `ST(lead, value)` stat, `CH(kind, ...)` chart, `x.scripture(ref, text, a, b)`
     scripture card (KJV unless he names another; check the wording against a Bible and the page shown in the episode).
   - A scene must run at least 0.9 s, an image scene at least 2 s (its brush reveal does not finish sooner).
   - A played news clip stays whole: `footage_window(x, SLUG, a, b)` shows the episode's own picture as a 16:9
     window with burned-in subtitles intact; add `x.credit(...)` over the same stretch.
   - Outside b-roll files: `x.wide(file, a, b, t=..., who="Name", views=N)` (window, name, and the view count when it
     is 3M or more, else `followers=`), `x.cover(file, a, b, t=..., centre=0.5)` (full screen). A clip must fit the
     line it sits on. Pass `flash_into_broll=True` to `done()` when b-roll follows the talking head directly.
   - `x.logo("Grand Theft Auto", "/path/logo.png")` shows a logo in place of those caption words.
   - Fixes: `x.fix(old, new)`, `x.insert_words(...)` for a missed line, `x.cut_out(a, b)` to close a gap or shorten
     silent applause, `x.retime(phrase, after, [(a, b), ...])` where music under speech crammed the word times.
   - Boxed stretches are enlarged and soft: `done()` prints how much is left on screen; cover what you can.
   - Music: an album track number or a file path in `done(..., track=)`. Match tracks to clips with
     `mcp__earshot__rank` over the music folder when earshot is connected (one plain description of the mood each
     clip needs, a different track per clip), otherwise spread the tracks and say the match was not checked by ear.

7. **Check stills** (every cut-away late in its run, every accented caption at its last frame):
   ```bash
   python3 -I ~/.claude/skills/td-shorts/scripts/mkstills.py "<WORK>" 01-short-title
   ```
   Look at `WORK/stills/sheet-<slug>.jpg` and the full-size stills of anything doubtful. Fix, re-run the board, re-check.

8. **Render when the user says so** (about 5 min per clip; `V=v2` for a new version):
   ```bash
   nohup ~/.claude/skills/td-shorts/scripts/render.sh "<WORK>" > "<WORK>/render-queue.log" 2>&1 &
   ```
   It prints the cut check and text check per clip. A flagged cut inside crowd noise is not a clipped word; a flagged
   word is. Re-transcribe each final and confirm the hook and the ending are whole. Then pull a frame strip, look at
   it, and send the files from `WORK/final/`. Say plainly what was not watched in motion or heard.

## The look

- **Palette `crimson`:** accent #A61B26, paper #D9D1B8, ink #3B3636, caption accent #E5343F.
- **Grade:** ember-noir (`assets/ember-noir.filter`), studio blues and cyans desaturated, soft fade at the bottom of
  the talking head (never a hard black bar), light grain, faint raster, half-strength vignette.
- **Lower third:** hidden by smearing the rows above it, not cropped, so the host keeps headroom.
- **Motion:** on twos, no bounce, slow steady camera across one connected sheet per board, one continuous line.
- **Drawings:** black brush-ink, two-tone, cut-paper shapes (`assets/ink-style.txt`). A game controller is a
  PlayStation 5 DualSense; a car is a Ferrari Testarossa.
- **Music:** the album "OBSIDIAN - Trailer Tension" (Universal Production Music EN113), licensed, not in this repo:
  see `MUSIC.md`.

## 16:9 (the td-vod intro)

The td-vod skill opens each VOD with a 60 s intro in this look at 16:9 (Lucas, 2026-12-08). Same steps, with:
- `prep.py WORK --aspect 16:9` (or `TD_ASPECT=16:9`): 1920x1080 edits, clips in `WORK/wide/`. The host box keeps the
  show's own layout (beside the article or the guest), played clips are enlarged to full frame, the lower third is hidden.
- `TD_ASPECT=16:9 render.sh WORK`. `mkstills.py` makes a landscape sheet on its own.
- At 16:9 the captions sit in the lower third and a source credit sits top left. `footage_window` is not needed (the
  episode's picture is already 16:9). Boards, quotes, lists and ink drawings lay out on the wider sheet as they are.
- Clip names `intro-<short-title>`, so they never share an edit folder with a vertical clip of the same episode.
- End the board script with `x.endcard()` before `done()`: 4 s after the last word on a paper board with the red line,
  the Trumpet Daily wordmark (`assets/td-wordmark.png`, kept in its own colours, 72% of the width, centred) brushed
  on over about 2 s, with faint scanlines (raster 0.3) over the whole board (Lucas, 2026-12-08).
- 16:9 edits get a much lighter vignette (0.12) and bottom fade than the vertical clips (Lucas, 2026-12-08).

## The Life and Teachings look (`TD_LOOK=teachings`)

For Life and Teachings talks, export `TD_LOOK=teachings` before `prep.py`, every board script and `render.sh`. It follows
the Life and Teachings short-clip style guide v1.1 (PCG brand); the Art Department approves brand decisions.

- **Palette `teachings`:** Paper Gold #F2E187 (pulp texture), Deep Blue #03658C for type and ink on paper, Accent Blue
  #0388A6 for the line and key phrases, Linen #F1ECE5 on Accent Blue, Caption Gold #E8C124 for the accent word over the
  speaker (underlined), white running captions, Warning Red #AE1A1F for a line that names evil (rare). Teal is retired.
- **Grade:** light and natural (no ember-noir, no blue desaturation); the dark bottom fade stays.
- **Drawings:** the same brush-ink style, set in Deep Blue on the paper.
- **Clips:** at most 5 per talk, 90 s or less with the hook; speaker on camera 30-40% (`save()` targets that).
- **Sound:** a very quiet click per caption word, one click per big line on paper, a medium whoosh on the big changes.
  No pops, hits, stingers or risers. Mastered to -14 LUFS.
- **Music:** classical or neoclassical, reverent with forward motion, a different track per clip matched to its subject
  (warning, lament, hope); never a slow drone, never upbeat. Use the Universal Production Music album LTMP124 (on the
  user's Google Drive in "KOD VODs music"), not OBSIDIAN: copy it to `WORK/music/` and pass the file as `track=`.

## The GTA 6 campaign extras

The streamer b-roll library of the GTA 6 clips (named moments, view and follower counts, content exclusions) is not
part of this skill: it points at a clip collection on the Mac where those clips were made
(`~/Downloads/td-work/vertical/gta_common.py`, collection `~/Desktop/BTB ads/GTA6 Viral Clips`). On that Mac, GTA
clips still build from there. Rules that carried over are in this file: the clip fits its line, gameplay over trailer
reactions, badge numbers, credits, no sexualized content.

## Gotchas

- Parakeet (used inside prep for the per-clip transcript too) mishears names: read every caption before storyboarding.
- The transcript on a news montage with music under speech crams word timings together: `x.retime`.
- A key word shown over a drawing must fit the drawing.
- Two sessions on the same episode: each keeps its own `WORK`; `prep.py` re-reads `layout.json` right before writing.
- The face tracker can fail silently: `prep.py` warns when the edl has no `faceTrack`.
- Leftover Remotion bundles in the system temp folder can fill the disk after many stills: clear `remotion-*` and
  `react-motion-*` folders there if space runs low.
- Long renders run detached (`nohup`), so a session restart does not kill them.
