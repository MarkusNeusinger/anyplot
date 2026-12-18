// The success path of the stale-chunk reload guard (staleChunk.ts): a route
// has rendered here, so an automatic reload spent on another address is over
// and that address may heal itself again after the next deploy.
//
// It is the element of the pathless route that carries the errorElement
// (routes/index.tsx), so the error boundary replaces it: a page that fails
// never runs it. RootLayout cannot host it, because the layout stays mounted
// when the boundary below it catches, and could not tell a failed page from a
// rendered one.
import { useEffect } from 'react';

import { Outlet, useLocation } from 'react-router-dom';

import { releaseAutoReload } from 'src/routes/staleChunk';

export function ReleaseReloadGuard() {
  const { pathname } = useLocation();
  useEffect(() => {
    releaseAutoReload(pathname);
  }, [pathname]);
  return <Outlet />;
}
