import CssBaseline from '@mui/material/CssBaseline';
import { ThemeProvider } from '@mui/material/styles';

import { AppRouter } from 'src/routes';
import { theme } from 'src/theme';

export function App() {
  // `useThemeMode` owns the mode: it writes `data-theme` and the storage key. Without these two
  // nulls MUI would write both itself and follow the OS over the visitor's choice.
  return (
    <ThemeProvider theme={theme} colorSchemeNode={null} storageManager={null}>
      <CssBaseline />
      <AppRouter />
    </ThemeProvider>
  );
}
