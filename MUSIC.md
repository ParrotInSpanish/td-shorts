# Music for td-shorts

The clips use licensed production music (Universal Production Music, album EN113 "OBSIDIAN: Trailer Tension", all main versions, ten instrumental tracks), so it is **not in this repo**. All ten tracks (every one was used in the GTA 6 clips) are in a private Google Drive folder:

**TD shorts music**: https://drive.google.com/drive/folders/1201Er87QOVHcuYRl0ohbqHKAySDYowvO

Only the Google account that owns the folder (or one it has been shared with) can open it. The tracks belong in `~/.config/td-shorts/music/` with their file names unchanged: `done(x, SLUG, track=<n>)` picks a track by the number in its name. The files are the originals, not re-encoded.

| # | Track | File | Drive file ID |
|---|-------|------|---------------|
| 1 | No Way Back | `UPM_EN113_1_No_Way_Back_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276340.mp3` | `1ZkykUH9_01o9LjC6VbW9hCrhimolXpgc` |
| 2 | Shadow Protocol | `UPM_EN113_2_Shadow_Protocol_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276351.mp3` | `1mK74v35Oofhxs175wpYa_ns2iNn3vuNS` |
| 3 | Vengeance | `UPM_EN113_3_Vengeance_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276362.mp3` | `1HvoKZ5konEHu4YL8l9w9FRBdVrYcQmYL` |
| 4 | Reckoning Awaits | `UPM_EN113_4_Reckoning_Awaits_Instrumental_Hou_2276373.mp3` | `1m5PKicsXTQB4XNia3TCNm8LvP3jR307l` |
| 5 | Entangled | `UPM_EN113_5_Entangled_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276384.mp3` | `1ufZ0w1Rijn-ubYekm0butBRq1-lPErxh` |
| 6 | Fractured Evidence | `UPM_EN113_6_Fractured_Evidence_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276395.mp3` | `1S2x0KBRh-nc2qqkwSl_fjWxn-YhWJHFy` |
| 7 | Where Shadows Lie | `UPM_EN113_7_Where_Shadows_Lie_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276406.mp3` | `1QT39zIaVTq31v4zNBP1ae_hKbLIbBNBt` |
| 8 | Emerging Truth | `UPM_EN113_8_Emerging_Truth_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276417.mp3` | `1xcRmD2hVy_0E1HsA-1sSxyQpxuThg-Qm` |
| 9 | Vanishing Hour | `UPM_EN113_9_Vanishing_Hour_Instrumental_Hou_2276428.mp3` | `1_wdQtdrwApUqPFRDqBskUDnZzOtUq33D` |
| 10 | Echoes Of The Unseen | `UPM_EN113_10_Echoes_Of_The_Unseen_Instrumental_Gregory_Pashley_Whittaker_Gilbey_2276439.mp3` | `1amx6gIqT53SB5YDCtH_MJcOMOTHhKzeh` |

## How to pull them

Pick one.

**1. In a browser (no tools needed).** Open the folder link while signed in to the Google account that owns it, choose Download (Drive zips the folder), then:

```bash
mkdir -p ~/.config/td-shorts/music && unzip -j -o ~/Downloads/"TD shorts music"*.zip -d ~/.config/td-shorts/music
```

**2. Ask Claude, if the Google Drive connector is connected.** Say: "pull the TD shorts music". Claude downloads each file ID in the table above with the connector's download tool and saves it under `~/.config/td-shorts/music/` with the file name from the table.

**3. Google Drive for desktop.** If Drive is synced on the Mac:

```bash
mkdir -p ~/.config/td-shorts/music && cp ~/Library/CloudStorage/GoogleDrive-*/"My Drive/TD shorts music"/*.mp3 ~/.config/td-shorts/music/
```

Then check:

```bash
bash ~/.claude/skills/td-shorts/scripts/setup.sh --check
```

It reports `ok music folder (10 tracks ...)` when they are in place.

## Using other music

Any folder of dark, solemn instrumental tracks works: put them in `~/.config/td-shorts/music/`, point `TD_SHORTS_MUSIC` at a folder, or pass a file path as `track=`. Files that do not follow the album's naming are picked in name order.
