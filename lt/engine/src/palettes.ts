import type {PaletteName} from './types';

// Colours sampled from @dopemotionzone reels (see references/style-analysis.md)
export type Palette = {
  accent: string;
  accentInk: string; // text colour on top of accent
  paper: string;
  grid: string;
  ink: string;
  caption: string;
  serifMain: boolean;
  grade: string; // CSS filter applied to the talking-head footage
  boxAccent?: boolean; // dark accents: set the big caption word in accentInk on a solid accent block
  danger?: string; // a red that sits in the palette, for a line that names evil / a warning (quote role 'danger')
  captionAccent?: string; // accent used for caption words over footage (a dark accent needs a lifted tint to stay readable)
  texture?: 'pulp'; // organic paper instead of the flat sheet + grid (baked tiles in public/paper/)
};

export const PALETTES: Record<PaletteName, Palette> = {
  ember: {accent: '#EF7131', accentInk: '#FFFFFF', paper: '#F2F2F0', grid: 'rgba(0,0,0,0.055)', ink: '#0C0C0C', caption: '#FFFFFF', serifMain: false, grade: 'contrast(1.06) saturate(1.04)'},
  cobalt: {accent: '#125ADE', accentInk: '#FFFFFF', paper: '#F4F3EE', grid: 'rgba(18,90,222,0.06)', ink: '#111111', caption: '#FFFFFF', serifMain: false, grade: 'contrast(1.05) saturate(0.95)'},
  lime: {accent: '#B4E61E', accentInk: '#0C0C0C', paper: '#FCFCFA', grid: 'rgba(0,0,0,0.045)', ink: '#0C0C0C', caption: '#FFFFFF', serifMain: false, grade: 'contrast(1.04) brightness(1.03)'},
  sepia: {accent: '#EA9006', accentInk: '#1A1208', paper: '#F6EFE6', grid: 'rgba(120,70,20,0.07)', ink: '#1E1A16', caption: '#FFF8EE', serifMain: true, grade: 'sepia(0.28) saturate(0.95) contrast(1.06) brightness(0.98)'},
  // user palette (color.adobe.com): #A61B26 red, #D9D1B8 cream, #D9AB9A dusty pink, #A63C3C brick, #595454 warm grey
  crimson: {accent: '#A61B26', accentInk: '#F3EEE2', paper: '#D9D1B8', grid: 'rgba(166,60,60,0.10)', ink: '#3B3636', caption: '#F3EEE2', serifMain: false, grade: 'contrast(1.04) saturate(0.95)', captionAccent: '#E5343F'},
  // LifeAndTeachings palette (color.adobe.com): #03658C deep blue, #0388A6 blue, #06ADBF teal, #D9BE36 gold, #F2D785 light gold
  // colours from the Life and Teachings short-clip style guide v1.1 (PCG brand): Paper Gold = PCG Gold 55%, Caption Gold =
  // PCG Gold, Warning Red = PT Red; Deep Blue and Accent Blue are approved for these shorts only. Teal is retired.
  // Linen #F1ECE5 (type on Accent Blue) is the neutral shared by all our brands; it replaced Cream #FBF3D6 on 2026-11-19.
  teachings: {accent: '#0388A6', accentInk: '#F1ECE5', paper: '#F2E187', grid: 'rgba(3,101,140,0.10)', ink: '#03658C', caption: '#FFFFFF', serifMain: false, grade: 'contrast(1.04) saturate(0.97)', captionAccent: '#E8C124', danger: '#AE1A1F', texture: 'pulp'},
  mono: {accent: '#FFFFFF', accentInk: '#0C0C0C', paper: '#EFEFEC', grid: 'rgba(0,0,0,0.05)', ink: '#0C0C0C', caption: '#FFFFFF', serifMain: false, grade: 'grayscale(1) contrast(1.1)'},
};
