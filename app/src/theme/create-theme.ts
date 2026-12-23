import { createTheme } from '@mui/material/styles';

import { components } from 'src/theme/components';
import { darkPalette, lightPalette } from 'src/theme/palette';
import { typographyOptions } from 'src/theme/typography';

declare module '@mui/material/styles' {
  interface CssThemeVariables {
    enabled: true;
  }
}

export const theme = createTheme({
  cssVariables: { colorSchemeSelector: '[data-theme="%s"]', disableCssColorScheme: true },
  colorSchemes: { light: { palette: lightPalette }, dark: { palette: darkPalette } },
  // The resolved px function: left out, MUI writes every gap as `calc(n * var(--mui-spacing))`.
  spacing: createTheme().spacing,
  typography: typographyOptions,
  shape: {
    borderRadius: 12,
  },
  components,
});
