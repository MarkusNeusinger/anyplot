import matrixData from 'src/data/paletteMatrices.json';
import type { CompPalette } from 'src/sections/palette/types';

export const [DE_T_BAD, DE_T_WARN, DE_T_OK] = matrixData.thresholds; // 5 / 10 / 15, anyplot's own scale

const OKABE_ITO: CompPalette = {
  id: 'okabe',
  name: 'Okabe-Ito',
  href: 'https://jfly.uni-koeln.de/color/',
  hexes: [
    { hex: '#009E73', L: 0.62, C: 0.13, H: 165.5 },
    { hex: '#D55E00', L: 0.621, C: 0.17, H: 47.5 },
    { hex: '#0072B2', L: 0.532, C: 0.131, H: 244.0 },
    { hex: '#CC79A7', L: 0.679, C: 0.118, H: 346.3 },
    { hex: '#E69F00', L: 0.753, C: 0.158, H: 76.8 },
    { hex: '#56B4E9', L: 0.735, C: 0.117, H: 236.2 },
    { hex: '#F0E442', L: 0.902, C: 0.172, H: 105.0 },
  ],
};

const TOL_MUTED: CompPalette = {
  id: 'tol',
  name: 'Tol muted',
  href: 'https://personal.sron.nl/~pault/',
  hexes: [
    { hex: '#332288', L: 0.347, C: 0.159, H: 281.8 },
    { hex: '#88CCEE', L: 0.812, C: 0.084, H: 230.8 },
    { hex: '#44AA99', L: 0.674, C: 0.098, H: 180.4 },
    { hex: '#117733', L: 0.499, C: 0.135, H: 148.6 },
    { hex: '#999933', L: 0.663, C: 0.123, H: 109.3 },
    { hex: '#DDCC77', L: 0.841, C: 0.108, H: 98.3 },
    { hex: '#CC6677', L: 0.635, C: 0.13, H: 11.0 },
    { hex: '#882255', L: 0.432, C: 0.145, H: 354.5 },
    { hex: '#AA4499', L: 0.553, C: 0.167, H: 334.6 },
  ],
};

const SET2: CompPalette = {
  id: 'set2',
  name: 'ColorBrewer Set2',
  href: 'https://colorbrewer2.org',
  hexes: [
    { hex: '#66C2A5', L: 0.749, C: 0.099, H: 170.8 },
    { hex: '#FC8D62', L: 0.755, C: 0.147, H: 41.5 },
    { hex: '#8DA0CB', L: 0.707, C: 0.067, H: 266.1 },
    { hex: '#E78AC3', L: 0.748, C: 0.132, H: 343.3 },
    { hex: '#A6D854', L: 0.821, C: 0.169, H: 127.3 },
    { hex: '#FFD92F', L: 0.892, C: 0.173, H: 95.2 },
    { hex: '#E5C494', L: 0.837, C: 0.073, H: 76.8 },
    { hex: '#B3B3B3', L: 0.767, C: 0.0, H: 89.9 },
  ],
};

const ANYPLOT_PREV: CompPalette = {
  id: 'prev',
  name: 'anyplot v1 (previous live)',
  hexes: [
    { hex: '#009E73', L: 0.62, C: 0.13, H: 165.5 },
    { hex: '#9418DB', L: 0.529, C: 0.259, H: 307.4 },
    { hex: '#B71D27', L: 0.503, C: 0.187, H: 24.7 },
    { hex: '#16B8F3', L: 0.735, C: 0.145, H: 231.0 },
    { hex: '#99B314', L: 0.722, C: 0.167, H: 119.8 },
    { hex: '#D359A7', L: 0.643, C: 0.176, H: 344.0 },
    { hex: '#BA843E', L: 0.654, C: 0.109, H: 70.8 },
  ],
};

export const COMPARISONS: CompPalette[] = [OKABE_ITO, TOL_MUTED, SET2, ANYPLOT_PREV];

/** OKLCH (L 0..1, C, H°) → sRGB [r,g,b] 0..255, clamped to gamut.
 *  Björn Ottosson's OKLab→linear-sRGB matrices. Used to paint the wheel disk
 *  per-pixel so the hue ring is seamless (no conic-gradient facets). */
export function oklchToRgb(L: number, C: number, H: number): [number, number, number] {
  const h = (H * Math.PI) / 180;
  const a = C * Math.cos(h);
  const b = C * Math.sin(h);
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = L - 0.0894841775 * a - 1.291485548 * b;
  const l = l_ * l_ * l_;
  const m = m_ * m_ * m_;
  const s = s_ * s_ * s_;
  const lin = (c: number) => {
    const v = c <= 0.0031308 ? 12.92 * c : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
    return Math.max(0, Math.min(1, v));
  };
  const r = lin(+4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s);
  const g = lin(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s);
  const bb = lin(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s);
  return [Math.round(r * 255), Math.round(g * 255), Math.round(bb * 255)];
}

/** 5-point star polygon points string, centred at (cx,cy). */
export function starPoints(cx: number, cy: number, rOuter: number, rInner: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 10; i++) {
    const r = i % 2 === 0 ? rOuter : rInner;
    // start at 12 o'clock, go clockwise
    const ang = Math.PI / 2 - (i * Math.PI) / 5;
    pts.push(`${(cx + Math.cos(ang) * r).toFixed(2)},${(cy - Math.sin(ang) * r).toFixed(2)}`);
  }
  return pts.join(' ');
}

/** The two inks a swatch label can take: the light theme's --ink and the dark theme's. */
export const INK_DARK = '#1A1A17';
export const INK_LIGHT = '#F0EFE8';

/** WCAG 2.x relative luminance (0..1) of a `#RRGGBB` or `RRGGBB` colour. */
export function relativeLuminance(hex: string): number {
  const s = hex.replace('#', '');
  const r = parseInt(s.slice(0, 2), 16) / 255;
  const g = parseInt(s.slice(2, 4), 16) / 255;
  const b = parseInt(s.slice(4, 6), 16) / 255;
  const lin = (c: number) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

/** WCAG 2.x contrast ratio between two colours, from 1 (same) to 21 (black on white). */
export function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(a);
  const lb = relativeLuminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/**
 * The label ink for text set on the swatch `hex`: whichever of INK_DARK and INK_LIGHT has the
 * higher WCAG contrast ratio against it, the dark ink on a tie. A fixed luminance cut-off picks
 * the wrong ink for mid-tone hues such as cyan or lime, which read far better in dark ink.
 */
export function textOn(hex: string): string {
  return contrastRatio(INK_DARK, hex) >= contrastRatio(INK_LIGHT, hex) ? INK_DARK : INK_LIGHT;
}

/** Background tint for a ΔE cell — low distance is the problem, so <5 is the
 *  loudest. Mirrors _palette_common.cell_class thresholds. */
export function deltaECellBg(v: number): string {
  if (v <= 0) return 'transparent'; // diagonal
  if (v < DE_T_BAD) return 'rgba(174, 48, 48, 0.26)'; // <5 indistinguishable
  if (v < DE_T_WARN) return 'rgba(189, 130, 51, 0.22)'; // <10 weak
  if (v < DE_T_OK) return 'rgba(221, 204, 119, 0.18)'; // <15 acceptable
  return 'transparent'; // >=15 comfortable
}

// Theme-adaptive tooltip. MUI's default tooltip is a fixed dark grey that
// ignores the page's light/dark mode, so paint it from the design tokens —
// they cascade from :root / [data-theme="dark"] on <html> into the portal.
export const tooltipSlotProps = {
  tooltip: {
    sx: {
      bgcolor: 'var(--bg-elevated)',
      color: 'var(--ink)',
      border: '1px solid var(--rule)',
      boxShadow: '0 6px 24px rgba(0, 0, 0, 0.18)',
      maxWidth: 320,
    },
  },
};

// ─────────────────────────────────────────────────────────────────────────────
// Layout
// ─────────────────────────────────────────────────────────────────────────────

export const sectionSx = { py: { xs: 2, md: 3 } };
export const proseColumnSx = { maxWidth: 880, mx: 'auto' };

// ─────────────────────────────────────────────────────────────────────────────
// Continuous ramps
// ─────────────────────────────────────────────────────────────────────────────

export type RampTheme = 'light' | 'dark';
export type RampUse = 'fields' | 'marks';

/** Stops of one ramp, low → high: their positions (0 to 1) and their colours. */
export interface RampStops {
  at: number[];
  hex: string[];
}

// The same stops as core/palette.py, the style guide and the JS render harness
// (tests/unit/core/test_palette.py holds the copies equal).
export const SEQ_STOPS: Record<RampUse, Record<RampTheme, RampStops>> = {
  fields: {
    light: { at: [0, 0.369, 0.803, 1], hex: ['#66E2B2', '#009E73', '#024582', '#351E45'] },
    dark: { at: [0, 0.487, 1], hex: ['#404C02', '#009E73', '#CDD9FF'] },
  },
  marks: {
    light: { at: [0, 0.687, 1], hex: ['#009E73', '#024582', '#351E45'] },
    dark: { at: [0, 0.21, 1], hex: ['#6F7E20', '#009E73', '#CDD9FF'] },
  },
};

// The diverging midpoint: the page for fields; for marks a grey that keeps at least
// 3:1 against the page, the muted ink on light and a darker grey on dark, where the
// muted ink would outshine the poles.
const DIV_MIDPOINT: Record<RampUse, Record<RampTheme, string>> = {
  fields: { light: '#FAF8F1', dark: '#1A1A17' },
  marks: { light: '#6B6A63', dark: '#686762' },
};

export function divStops(use: RampUse, theme: RampTheme): RampStops {
  return { at: [0, 0.5, 1], hex: ['#AE3030', DIV_MIDPOINT[use][theme], '#4467A3'] };
}

/** A stop's position as a CSS percentage, to one decimal. */
export function stopPercent(at: number): string {
  return `${Math.round(at * 1000) / 10}%`;
}

/** A CSS gradient that places each stop at its position. */
export function rampGradient({ at, hex }: RampStops): string {
  const stops = hex.map((colour, i) => `${colour} ${stopPercent(at[i])}`);
  return `linear-gradient(to right, ${stops.join(', ')})`;
}

/** An inner stop this close to an end has its label lean away from that end's label. */
const NEAR_END = 0.25;

/**
 * Inline style that puts a stop's label under its stop: the end labels align with the
 * bar's edges so they stay inside it, and an inner label is centred on its colour. Centring
 * leaves the most room between two close inner stops, which a phone-wide bar needs. An inner
 * stop within a quarter of the bar from an end starts or ends its label at the stop instead,
 * away from the end's label, which a centred label would overlap on a phone-wide bar.
 */
export function stopLabelStyle(at: number): { left: string; transform: string } {
  const shift = at < NEAR_END ? '0%' : at > 1 - NEAR_END ? '-100%' : '-50%';
  return { left: stopPercent(at), transform: `translateX(${shift})` };
}
