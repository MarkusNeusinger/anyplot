import CssBaseline from '@mui/material/CssBaseline';
import { ThemeProvider } from '@mui/material/styles';

import { AppRouter } from 'src/routes';
import { theme } from 'src/theme';

export function App() {
  // `useThemeMode` owns the mode: it writes `data-theme` and stores the choice. MUI keeps a mode of
  // its own; without a null `colorSchemeNode` it would write that one, the OS preference, to
  // `data-theme` over the visitor's choice. The null `storageManager` keeps it out of the storage.
  return (
    <ThemeProvider theme={theme} colorSchemeNode={null} storageManager={null}>
      <CssBaseline />
      <AppRouter />
    </ThemeProvider>
  );
}
