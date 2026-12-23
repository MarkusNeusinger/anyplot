import { LIBRARIES } from 'src/constants';
import type { SpecStatus } from 'src/sections/debug/SpecMatrix';
import { colors, statusInk, tint } from 'src/theme';

type Status = keyof typeof statusInk;

export const countImpls = (spec: SpecStatus): number =>
  LIBRARIES.filter(lib => spec[lib as keyof SpecStatus] !== null).length;

function scoreStatus(score: number): Status {
  if (score >= 90) return 'success';
  if (score >= 75) return 'warning';
  return 'error';
}

function pingStatus(ms: number): Status {
  if (ms < 75) return 'success';
  if (ms < 200) return 'warning';
  return 'error';
}

// Words take the status ink of the theme; the tint behind a score and the ping bars are fills and
// take the palette's fixed hex.
export const scoreColor = (score: number | null): string =>
  score === null ? 'var(--ink-muted)' : statusInk[scoreStatus(score)];
export const scoreTint = (score: number): string => tint(colors[scoreStatus(score)]);
export const pingColor = (ms: number): string => statusInk[pingStatus(ms)];
export const pingFill = (ms: number): string => colors[pingStatus(ms)];

export function formatNum(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
}

export function formatDateShort(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}
