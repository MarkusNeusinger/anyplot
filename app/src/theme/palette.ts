import type { ThemeOptions } from '@mui/material/styles';

import { colors } from 'src/theme/tokens';

/**
 * The two MUI palettes of the site's theme. MUI computes hover and alpha shades from its palette, so
 * it takes raw colors, never `var(...)`: these are the values `src/styles/tokens.css` gives each
 * theme, pinned equal by `palette.test.ts`. MUI writes both out as CSS variables of its own and
 * picks one by `[data-theme]`, so an enabled stock control is legible in both themes without
 * any `sx`.
 */
export const lightPalette = {
  mode: 'light',
  primary: { main: colors.primary },
  text: { primary: colors.gray[800], secondary: colors.gray[600] },
  background: { default: colors.background },
} satisfies ThemeOptions['palette'];

export const darkPalette = {
  mode: 'dark',
  primary: { main: colors.primary },
  error: { main: '#e57373' },
  text: { primary: '#f0efe8', secondary: '#b8b7b0', disabled: 'rgba(240, 239, 232, 0.5)' },
  background: { default: '#121210', paper: '#242420' },
  divider: 'rgba(240, 239, 232, 0.15)',
  action: {
    active: '#b8b7b0',
    hover: 'rgba(240, 239, 232, 0.08)',
    selected: 'rgba(240, 239, 232, 0.16)',
    disabled: 'rgba(240, 239, 232, 0.5)',
    disabledBackground: 'rgba(240, 239, 232, 0.12)',
  },
} satisfies ThemeOptions['palette'];
