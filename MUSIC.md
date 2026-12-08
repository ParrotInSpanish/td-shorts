# Music for td-shorts

The clips use licensed production music (Universal Production Music, album EN113 "OBSIDIAN: Trailer Tension", all main versions, ten instrumental tracks), so it is **not in this repo**.

The tracks belong in `~/.config/td-shorts/music/` with their file names unchanged (`UPM_EN113_<n>_<Title>_Instrumental_...mp3`): `done(x, SLUG, track=<n>)` picks a track by the number in its name.

| # | Track |
|---|-------|
| 1 | No Way Back |
| 2 | Shadow Protocol |
| 3 | Vengeance |
| 4 | Reckoning Awaits |
| 5 | Entangled |
| 6 | Fractured Evidence |
| 7 | Where Shadows Lie |
| 8 | Emerging Truth |
| 9 | Vanishing Hour |
| 10 | Echoes Of The Unseen |

## Getting them onto another Mac

The album is not in a shared drive yet. On the Mac where the clips were first made it is at `~/Downloads/EN113_OBSIDIAN _ Trailer Tension (All main versions)/` (the skill reads it from there when `~/.config/td-shorts/music` is empty). Copy that folder across by AirDrop, a USB drive or your own cloud drive, or download the album again from Universal Production Music with the licensed account, then:

```bash
mkdir -p ~/.config/td-shorts/music && cp ~/Downloads/EN113_OBSIDIAN*/*.mp3 ~/.config/td-shorts/music/
```

Then check:

```bash
bash ~/.claude/skills/td-shorts/scripts/setup.sh --check
```

## Using other music

Any folder of dark, solemn instrumental tracks works: put them in `~/.config/td-shorts/music/`, point `TD_SHORTS_MUSIC` at a folder, or pass a file path as `track=`. Files that do not follow the album's naming are picked in name order.
