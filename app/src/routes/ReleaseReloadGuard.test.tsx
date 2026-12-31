import { render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ReleaseReloadGuard } from 'src/routes/ReleaseReloadGuard';
import { releaseAutoReload, RELOAD_KEY } from 'src/routes/staleChunk';

function renderAt(pathname: string, failing = false) {
  const router = createMemoryRouter(
    [
      {
        element: <ReleaseReloadGuard />,
        errorElement: <div>failed</div>,
        children: [
          {
            path: '*',
            loader: () => {
              if (failing) throw new Error('Failed to fetch dynamically imported module: /x.js');
              return null;
            },
            element: <div>page</div>,
          },
        ],
      },
    ],
    { initialEntries: [pathname] }
  );
  return render(<RouterProvider router={router} />);
}

describe('ReleaseReloadGuard', () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.spyOn(console, 'warn').mockImplementation(() => {});
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('releases a reload spent on another address once a page renders', async () => {
    sessionStorage.setItem(RELOAD_KEY, '/plots');
    renderAt('/specs');
    await screen.findByText('page');
    // The text is in the DOM before React has run the guard's effect.
    await waitFor(() => expect(sessionStorage.getItem(RELOAD_KEY)).toBeNull());
  });

  it('never releases the address the reload was spent on', async () => {
    sessionStorage.setItem(RELOAD_KEY, '/plots');
    renderAt('/plots');
    await screen.findByText('page');
    expect(sessionStorage.getItem(RELOAD_KEY)).toBe('/plots');
  });

  it('does not release when the page fails and the error element replaces it', async () => {
    sessionStorage.setItem(RELOAD_KEY, '/plots');
    renderAt('/specs', true);
    await screen.findByText('failed');
    expect(sessionStorage.getItem(RELOAD_KEY)).toBe('/plots');
  });

  it('tolerates a storage that throws', () => {
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('sessionStorage unavailable');
    });
    expect(() => releaseAutoReload('/')).not.toThrow();
  });
});
