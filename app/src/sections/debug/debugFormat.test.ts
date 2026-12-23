import { describe, expect, it } from 'vitest';

import { LIBRARIES } from 'src/constants';
import {
  countImpls,
  formatDateShort,
  formatNum,
  pingColor,
  pingFill,
  scoreColor,
  scoreTint,
} from 'src/sections/debug/debugFormat';
import type { SpecStatus } from 'src/sections/debug/SpecMatrix';
import { colors, statusInk, tint } from 'src/theme';

function makeSpec(overrides: Partial<SpecStatus> = {}): SpecStatus {
  return {
    id: 'scatter-basic',
    title: 'Basic Scatter',
    updated: '2026-01-15T12:00:00',
    avg_score: null,
    altair: null,
    bokeh: null,
    chartjs: null,
    d3: null,
    echarts: null,
    ggplot2: null,
    highcharts: null,
    letsplot: null,
    makie: null,
    matplotlib: null,
    muix: null,
    plotly: null,
    plotnine: null,
    pygal: null,
    seaborn: null,
    ...overrides,
  };
}

describe('debugFormat', () => {
  describe('countImpls', () => {
    it('counts non-null library scores across all libraries', () => {
      expect(countImpls(makeSpec())).toBe(0);
      expect(countImpls(makeSpec({ matplotlib: 95, seaborn: 91, d3: 88 }))).toBe(3);

      const fullOverrides = Object.fromEntries(
        LIBRARIES.map(lib => [lib, 92])
      ) as Partial<SpecStatus>;
      expect(countImpls(makeSpec(fullOverrides))).toBe(LIBRARIES.length);
    });
  });

  describe('scoreColor', () => {
    it('returns muted ink for null and threshold colors for scores', () => {
      expect(scoreColor(null)).toBe('var(--ink-muted)');
      expect(scoreColor(90)).toBe(statusInk.success);
      expect(scoreColor(96.5)).toBe(statusInk.success);
      expect(scoreColor(89.9)).toBe(statusInk.warning);
      expect(scoreColor(75)).toBe(statusInk.warning);
      expect(scoreColor(74.9)).toBe(statusInk.error);
      expect(scoreColor(50)).toBe(statusInk.error);
    });

    it('keeps the palette hex of the same threshold for the tint', () => {
      const fills = [colors.success, colors.warning, colors.error];
      expect([90, 75, 74.9].map(scoreTint)).toEqual(fills.map(tint));
    });
  });

  describe('formatNum', () => {
    it('formats millions, thousands, and smaller numbers', () => {
      expect(formatNum(1_000_000)).toBe('1.0M');
      expect(formatNum(2_450_000)).toBe('2.5M');
      expect(formatNum(1_000)).toBe('1.0K');
      expect(formatNum(15_640)).toBe('15.6K');
      expect(formatNum(999)).toBe((999).toLocaleString());
      expect(formatNum(0)).toBe('0');
    });
  });

  describe('formatDateShort', () => {
    it('formats valid ISO dates as short US month and day and returns invalid strings unchanged', () => {
      expect(formatDateShort('2026-01-15T12:00:00')).toBe('Jan 15');
      expect(formatDateShort('not-a-date')).toBe('not-a-date');
    });
  });

  describe('pingColor', () => {
    it('maps response latency to success, warning, and error thresholds', () => {
      expect(pingColor(0)).toBe(statusInk.success);
      expect(pingColor(42)).toBe(statusInk.success);
      expect(pingColor(74.9)).toBe(statusInk.success);
      expect(pingColor(75)).toBe(statusInk.warning);
      expect(pingColor(199.9)).toBe(statusInk.warning);
      expect(pingColor(200)).toBe(statusInk.error);
      expect(pingColor(500)).toBe(statusInk.error);
    });

    it('keeps the palette hex of the same threshold for the bars', () => {
      expect([74.9, 75, 200].map(pingFill)).toEqual([colors.success, colors.warning, colors.error]);
    });
  });
});
