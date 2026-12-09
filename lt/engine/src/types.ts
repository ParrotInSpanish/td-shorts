export type PaletteName = 'ember' | 'cobalt' | 'lime' | 'sepia' | 'mono' | 'crimson' | 'teachings';

export type Word = {text: string; start: number; end: number; role?: 'lead' | 'main'};

// plain  = one line of medium white words
// emph   = small lead line + one BIG main word (white)
// accent = small lead line + one BIG main word in the accent colour
// stat   = small lead line + HUGE uppercase main in accent (numbers, "48 HOURS")
// serif  = small lead line + big italic serif main (sepia look)
export type CaptionStyle = 'plain' | 'emph' | 'accent' | 'stat' | 'serif';

export type CaptionGroup = {start: number; end: number; style: CaptionStyle; words: Word[]};

// face centre in source fractions (0..1), sampled every `step` source seconds (scripts/facetrack.py)
export type FaceTrack = {step: number; x: number[]; y: number[]};

export type Segment = {srcStart: number; srcEnd: number; outStart: number; zoom: number; focusY?: number};

export type CardsCutaway = {
  type: 'cards';
  start: number;
  end: number;
  // 'words' = the spoken words appear as a black label above the deck
  // 'tag'   = a fixed orange tag (tagText) above the deck
  label: 'words' | 'tag';
  tagText?: string;
  // optional extra media (paths relative to the edit folder) used for the cards under the top card
  media?: string[];
};

export type ChipsCutaway = {
  type: 'chips';
  start: number;
  end: number;
  title: string;
  items: {text: string; at: number}[];
};

// one shot of a b-roll montage: `len` seconds of `src` from `trimStart`, cover-cropped around `focus` (0..1 of the source)
export type BrollShot = {src: string; trimStart?: number; len?: number; focus?: [number, number]; rate?: number; aspect?: number};
// full-screen b-roll. Optional extras (2026-11-18, streamer b-roll): focus = which part of a wide source the vertical
// crop keeps; rate = playback speed; zoom = [from, to] push; fit 'wide' = the whole 16:9 frame in a window over a blurred
// copy of itself; push = inside that window, move in on a region of the source (the streamer's facecam) at `at` seconds
// (absolute), corner marks drawn round it first; badge = channel + view count counting up; shots = a fast montage of
// back-to-back shots with a flash on each cut (src/trimStart then only name the first shot).
export type BrollCutaway = {
  type: 'broll'; start: number; end: number; src: string; trimStart?: number;
  focus?: [number, number]; rate?: number; zoom?: [number, number]; fit?: 'cover' | 'wide'; aspect?: number; // aspect = width / height of the window in 'wide' (default 16/9)
  push?: {rect: [number, number, number, number]; at: number; dur?: number};
  badge?: {views?: number; channel?: string; at?: number; label?: string; unit?: string}; // no views = the streamer's name alone; unit = text after the number (views 23934234, unit '+' -> 23,934,234+)
  shots?: BrollShot[];
};

export type PipCutaway = {type: 'pip'; start: number; end: number; items: {src: string; at: number}[]};

export type StatCard = {type: 'statcard'; start: number; end: number; lead: string; value: string; deco?: Deco};

// --- from the Pinterest reference reels (references/pin-animations.md) ---
export type Transition = 'cut' | 'flash' | 'bloom' | 'wipe';
export type Deco = 'blob' | 'line' | 'pulse' | 'none';

// italic serif bullet list building line by line (auto from detected lists)
export type ListCutaway = {type: 'list'; start: number; end: number; title?: string; titleAt?: number; items: {text: string; at: number}[]; deco?: Deco};
// chat bubbles popping inside a black circle; side 'right' = blue (sent), 'left' = grey
export type BubblesCutaway = {type: 'bubbles'; start: number; end: number; items: {text: string; at: number; side?: 'left' | 'right'}[]; deco?: Deco};
// ribbon strip drops from the top carrying `lead`, then folds out a floor panel with the big serif `word`
export type BannerCard = {type: 'banner'; start: number; end: number; lead: string; word: string; at?: number; deco?: Deco};
// cutout PNG (edit-folder path) flying in; `word` + `letterIndex` puts the image inside the word in place of a letter
// blend 'multiply' = an ink drawing on white: the white drops out and the ink sits on the paper; size = fraction of the frame width
export type ObjectCutaway = {type: 'object'; start: number; end: number; src: string; motion?: 'rise' | 'drop' | 'spin'; word?: string; letterIndex?: number; halftone?: boolean; deco?: Deco; blend?: 'multiply'; size?: number; wordAt?: number; reveal?: number; centerY?: number};
// the spoken line set as type: each line appears at `at` (absolute seconds); big / accent = heavy caps, serif = italic accent face, small = tracked label
export type QuoteCutaway = {type: 'quote'; start: number; end: number; lines: {text: string; role: 'big' | 'accent' | 'danger' | 'serif' | 'small'; at: number; fx?: 'sway'}[]; align?: 'left' | 'center'; deco?: Deco};

// discourse line drawn through a paper scene (components/Threads.tsx): the shape follows the thought
export type ThreadSpec = {kind: 'rise' | 'fall' | 'across' | 'drop' | 'fork' | 'cut' | 'orbit' | 'spiral' | 'strike' | 'steps'; segmented?: boolean; taper?: boolean; flip?: boolean; delay?: number};
// chart on paper (components/Charts.tsx): bars (+ jump arc), pie (donut), seats (hemicycle), timeline
export type ChartCutaway = {
  type: 'chart'; start: number; end: number; kind: 'bars' | 'pie' | 'seats' | 'timeline'; title?: string; note?: string; deco?: Deco;
  titleAt?: number; at?: number; noteAt?: number; // seconds into the scene when the main fill / the note lands (sync to the spoken number)
  bars?: {label: string; value: number; suffix?: string; accent?: boolean; at?: number}[]; max?: number; delta?: string; // bars
  pct?: number; label?: string; // pie (pct 0..1)
  total?: number; on?: number; unit?: string; // seats (unit also used by timeline)
  from?: string; to?: string; fromLabel?: string; toLabel?: string; ticks?: number; // timeline
};

// a verse as a card: reference, text, translation (default King James Version); variant picks the layout, key = the phrase lifted out in layout B
export type ScriptureCard = {type: 'scripture'; start: number; end: number; ref: string; text: string; version?: string; variant?: 'A' | 'B' | 'C'; key?: string; deco?: Deco};

export type Cutaway = (CardsCutaway | ChipsCutaway | BrollCutaway | PipCutaway | StatCard | ListCutaway | BubblesCutaway | BannerCard | ObjectCutaway | ChartCutaway | QuoteCutaway | ScriptureCard) & {
  thread?: ThreadSpec; // discourse line behind the scene
  fork?: number; // board line: splits in two at this time (seconds), two lanes run on through the next scenes
  labels?: {upper: string; lower: string; upperAt?: number; lowerAt?: number}; // on a fork scene: what each lane is, shown riding with it (fades in at upperAt / lowerAt)
  lane?: 'upper' | 'lower'; // board line after a fork: the lane kept bright in this scene (the other is faded)
  transIn?: Transition; // transition into the cut-away (flash / bloom / wipe / cut)
  transOut?: Transition; // transition back out
};

// an image laid over the talking head (a logo shown as the speaker names it): centred, `width` px wide, its middle at `y` (0..1 of the height)
export type Overlay = {src: string; start: number; end: number; width?: number; y?: number};

// a source credit kept on screen while another outlet's footage or audio plays (on top of everything, boards included)
export type Credit = {text: string; start: number; end: number};

export type Edl = {
  rasterSpans?: {start: number; end: number; amount: number}[]; // scanlines over graphics too (the td-vod logo board)
  overlays?: Overlay[];
  credits?: Credit[];
  version: 1;
  video: string; // relative to edit folder
  fps: number;
  width: number;
  height: number;
  duration: number; // output seconds
  src: {width: number; height: number; duration: number};
  palette: PaletteName;
  grain: number; // 0..1
  sfx: boolean;
  board?: boolean; // paper scenes that follow each other share one sheet: the camera pans between them and a route line connects them (components/Board.tsx)
  calm?: boolean; // no bounce: springs are critically damped, wobbles dropped
  musicBpm?: number; // tempo of the music bed: talking-head subtitle clicks land on this beat
  sound?: 'kod'; // KOD UI sound rules: one quiet click per word, one medium whoosh per move, nothing else (audioMix should then be music only)
  handle?: string | null;
  onTwos?: boolean; // graphics hold each pose for 2 frames (default true)
  crt?: number; // phosphor CRT look on graphics: 0 off, 1 default, ~1.5 heavy
  animSlow?: number; // animation speed factor: 1 = original snap, 1.6 default, higher = slower
  audioMixMusicOnly?: boolean; // audioMix holds music only (no earshot): the built-in synth SFX play as well
  audioMix?: string; // music + earshot effects stem (scripts/sound.py); replaces the built-in synth SFX
  font?: 'inter' | 'tablet'; // 'tablet' = Tablet Gothic (Adobe Fonts, installed on this Mac) at role-based widths and weights
  footageGrade?: string; // CSS filter on the footage; overrides palette.grade ('' = none, e.g. when the grade is baked into the video)
  footageFx?: {raster?: number; vignette?: number}; // FootageLook overlay strengths (0..1)
  sfxGain?: number; // gain on the KOD clicks and whooshes, set by sound.py from the voice level (1 = a voice at -21.8 LUFS)
  footageFade?: number; // the dark fade at the bottom of the talking head, under the captions (0..1, default 1)
  snapText?: boolean; // words land on their spoken frame (3-frame settle) instead of the slowed blur-reveal
  kinetic?: boolean; // image scenes show one big word-for-word caption instead of a title plus a small caption line
  voiceTrack?: string; // the voice as its own track (scripts/sound.py), cut sample-exactly; the footage then plays muted
  extraTrans?: {at: number; kind: Transition}[]; // extra transitions on footage cuts (e.g. the hard cut after the cold-open hook)
  faceTrack?: FaceTrack; // crop follows the face (vertical edits from wide footage)
  hud?: boolean; // HUD frame on paper scenes (default true)
  scribble?: boolean; // hand-drawn underline under accent/stat words (default true)
  depthShapes?: boolean; // blurred foreground shapes / drawn lines on paper scenes (default true)
  segments: Segment[];
  captions: CaptionGroup[];
  cutaways: Cutaway[];
};
