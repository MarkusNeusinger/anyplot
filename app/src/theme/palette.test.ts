import { describe, expect, it } from 'vitest';

import tokensCss from 'src/styles/tokens.css?raw';
import { colors, theme } from 'src/theme';
import { darkPalette, lightPalette } from 'src/theme/palette';
import { filledSubjectOpacity, statusInk, tint } from 'src/theme/tokens';

const THEMES = { light: ':root', dark: "[data-theme='dark']" } as const;
type SiteTheme = keyof typeof THEMES;

function token(mode: SiteTheme, name: string): string {
  const start = tokensCss.indexOf(`${THEMES[mode]} {`);
  const block = tokensCss.slice(start, tokensCss.indexOf('\n}', start));
  const value = block.match(new RegExp(`${name}:\\s*([^;]+);`))?.[1].trim();
  if (!value) throw new Error(`${name} is missing in ${mode}`);
  return value.toLowerCase();
}

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map(at => {
    const channel = parseInt(hex.slice(at, at + 2), 16) / 255;
    return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}

const INKS = [
  '--ink',
  '--ink-soft',
  '--ink-muted',
  '--ink-success',
  '--ink-warning',
  '--ink-error',
];
const SURFACES = ['--bg-page', '--bg-surface', '--bg-elevated'];

describe.each(['light', 'dark'] as const)('the %s theme', mode => {
  it('sets every text ink at 4.5:1 or more on every surface', () => {
    for (const ink of INKS)
      for (const surface of SURFACES)
        expect(
          contrast(token(mode, ink), token(mode, surface)),
          `${ink} on ${surface}`
        ).toBeGreaterThanOrEqual(4.5);
  });

  it.each([
    ['selected chip', colors.highlight.bg, colors.highlight.text],
    ['success', tint(colors.success), statusInk.success],
    ['warning', tint(colors.warning), statusInk.warning],
    ['error', tint(colors.error), statusInk.error],
  ])('keeps the words of a %s at 4.5:1 or more on its tint', (_, background, text) => {
    const [, fill, share, under] =
      /^color-mix\(in srgb, (#\w{6}) (\d+)%, var\((--[\w-]+)\)\)$/.exec(background)!;
    const surface = token(mode, under);
    const mixed = [1, 3, 5].map(at => {
      const [over, below] = [fill, surface].map(hex => parseInt(hex.slice(at, at + 2), 16));
      const channel = below + ((over - below) * Number(share)) / 100;
      return Math.round(channel).toString(16).padStart(2, '0');
    });
    const ink = token(mode, /^var\((.+)\)$/.exec(text)![1]);
    expect(contrast(ink, `#${mixed.join('')}`)).toBeGreaterThanOrEqual(4.5);
  });

  it('gives MUI the values of tokens.css', () => {
    const palette = mode === 'light' ? lightPalette : darkPalette;
    expect(palette.text.primary.toLowerCase()).toBe(token(mode, '--ink'));
    expect(palette.text.secondary.toLowerCase()).toBe(token(mode, '--ink-soft'));
    expect(palette.background.default.toLowerCase()).toBe(token(mode, '--bg-page'));
  });

  it('keeps the faded subject on the filled button at 4.5:1 or more', () => {
    const [text, button] = [token(mode, '--bg-page'), token(mode, '--ink')];
    const faded = text.replace(/[\da-f]{2}/g, (part, at: number) => {
      const below = parseInt(button.slice(at, at + 2), 16);
      const channel = below + (parseInt(part, 16) - below) * filledSubjectOpacity;
      return Math.round(channel).toString(16).padStart(2, '0');
    });
    expect(contrast(faded, button)).toBeGreaterThanOrEqual(4.5);
  });
});

it('gives the dark theme its own surface, rule, icon and error colors', () => {
  expect(darkPalette.background.paper).toBe(token('dark', '--bg-elevated'));
  expect(darkPalette.divider).toBe(token('dark', '--rule'));
  expect(darkPalette.action.active).toBe(token('dark', '--ink-soft'));
  expect(darkPalette.error.main).toBe(token('dark', '--ink-error'));
});

it('switches MUI by the site’s own attribute', () => {
  expect(theme.getColorSchemeSelector('dark')).toContain('[data-theme="dark"]');
  const sheets = JSON.stringify(theme.generateStyleSheets());
  expect(sheets).toContain('--mui-palette-action-active');
  expect(sheets).not.toContain('"colorScheme"');
});
