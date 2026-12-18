import {
  isRouteErrorResponse,
  Link as RouterLink,
  useLocation,
  useRouteError,
} from 'react-router-dom';

import HomeIcon from '@mui/icons-material/Home';
import RefreshIcon from '@mui/icons-material/Refresh';
import Alert from '@mui/material/Alert';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import CircularProgress from '@mui/material/CircularProgress';
import Typography from '@mui/material/Typography';

import { CONFIG } from 'src/global-config';
import { NotFoundPage } from 'src/pages/NotFoundPage';
import { paths } from 'src/routes/paths';
import { useStaleChunkReload } from 'src/routes/staleChunk';

function extractMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === 'string') return error;
  if (error && typeof error === 'object') {
    const maybe = (error as { message?: unknown }).message;
    if (typeof maybe === 'string') return maybe;
  }
  return '';
}

function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === 'string') return error;
  // Both raw Response objects and react-router's ErrorResponse wrapper expose
  // status/statusText — JSON.stringify alone would yield "{}" for a raw Response.
  if (error instanceof Response || isRouteErrorResponse(error)) {
    const statusText = (error as { statusText?: string }).statusText;
    return `${error.status} ${statusText || 'Response'}`.trim();
  }
  const fromMessage = extractMessage(error);
  if (fromMessage) return fromMessage;
  try {
    const json = JSON.stringify(error);
    if (json && json !== '{}') return json;
  } catch {
    // fall through to String(error)
  }
  return String(error);
}

/**
 * Route-level error boundary for the React Router data router. Catches errors
 * thrown from route loaders, actions, lazy imports, and child components.
 *
 * Chunk load failures after a deploy are transient — the user's HTML references
 * old hashed bundles that no longer exist. We reload once per address
 * automatically to pick up the fresh bundle; the loop guard and its release
 * live in src/routes/staleChunk.ts.
 */
export function RouteErrorBoundary() {
  // Keyed by the navigation: the router keeps the same error element mounted
  // when one failed navigation leads to another (a loader or lazy import that
  // throws again), and the reload decision in useStaleChunkReload is frozen at
  // mount. Without the key, a fresh address would inherit the earlier one's
  // "no reload" and never heal itself.
  const { key } = useLocation();
  return <RouteErrorContent key={key} />;
}

function RouteErrorContent() {
  const error = useRouteError();
  const { stale: chunkError, reloading: shouldAttemptReload } = useStaleChunkReload(error);

  if (isRouteErrorResponse(error) && error.status === 404) {
    return <NotFoundPage />;
  }

  if (shouldAttemptReload) {
    return (
      <Box
        sx={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          minHeight: '50vh',
          gap: 2,
        }}
      >
        <CircularProgress size={32} />
        <Typography variant="body2" sx={{ color: 'var(--ink-muted)' }}>
          Loading the latest version…
        </Typography>
      </Box>
    );
  }

  const title = chunkError ? 'A new version is available' : 'Something went wrong';
  const body = chunkError
    ? 'The page could not be loaded because the app has been updated. Reload to get the latest version.'
    : 'An unexpected error occurred while loading this page.';

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: '50vh',
        padding: 4,
        textAlign: 'center',
      }}
    >
      <Alert severity={chunkError ? 'info' : 'error'} sx={{ maxWidth: 500, width: '100%', mb: 3 }}>
        <Typography variant="h6" component="div" sx={{ fontWeight: 600, mb: 1 }}>
          {title}
        </Typography>
        <Typography variant="body2" sx={{ color: 'var(--ink-muted)' }}>
          {body}
        </Typography>
        {CONFIG.isDev && (
          <Typography
            variant="caption"
            component="pre"
            sx={{
              mt: 2,
              p: 1,
              bgcolor: 'var(--bg-surface)',
              color: 'var(--ink-soft)',
              borderRadius: 1,
              overflow: 'auto',
              maxHeight: 120,
              textAlign: 'left',
              fontFamily: 'monospace',
            }}
          >
            {errorMessage(error)}
          </Typography>
        )}
      </Alert>

      <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap', justifyContent: 'center' }}>
        <Button
          variant="contained"
          startIcon={<RefreshIcon />}
          onClick={() => window.location.reload()}
          sx={{ textTransform: 'none' }}
        >
          Reload Page
        </Button>
        <Button
          component={RouterLink}
          to={paths.home}
          variant="outlined"
          startIcon={<HomeIcon />}
          sx={{ textTransform: 'none' }}
        >
          Go Home
        </Button>
      </Box>
    </Box>
  );
}
