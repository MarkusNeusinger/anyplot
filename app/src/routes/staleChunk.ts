// Recovery from a stale chunk, shared by the route error surface
// (RouteErrorBoundary) and the success path (ReleaseReloadGuard).
//
// A lazy route chunk that no longer exists is the one route error a reload
// fixes: an open tab still runs the bundle of the deploy before, and its chunk
// names point at files the new deploy replaced. So the error surface reloads
// once by itself.
//
// "Once" means once per ADDRESS. The guard remembers in sessionStorage, which
// survives the reload it guards, the pathname it reloaded for:
//   * a second failure at that same address is the loop the guard exists for:
//     an index.html that keeps naming dead chunks (a stale cache, a missing
//     file, a blocker) would fail, reload and fail again forever. It gets the
//     manual page;
//   * a failure at any OTHER address is a later deploy met on a later
//     navigation, and gets a reload of its own;
//   * a route that renders at another address ends the episode
//     (`releaseAutoReload`, from ReleaseReloadGuard), so even the same address
//     can heal again after the next deploy.
//
// The success path never releases the address it reloaded for: a route could
// commit something at that address before the failing chunk, and releasing on
// that commit would re-arm the reload in every document of the loop. Releasing
// only for other addresses cannot, because a loop never leaves its address.
//
// Fail closed: where sessionStorage throws, or a write does not stick, there is
// no memory and therefore no automatic reload. An unguarded reload is the one
// case that can spin a tab forever.
import { useEffect, useState } from 'react';

import { useLocation } from 'react-router-dom';

/** The sessionStorage key; its value is the pathname of the last automatic
 *  reload. Older builds stored a timestamp there: such a leftover names no
 *  address, so it neither blocks a reload nor survives the next release. */
export const RELOAD_KEY = 'anyplot:chunk-reload-attempt';

function messageOf(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === 'string') return error;
  if (error && typeof error === 'object') {
    const maybe = (error as { message?: unknown }).message;
    if (typeof maybe === 'string') return maybe;
  }
  return '';
}

/** The wordings browsers use for "the module you asked for isn't there":
 *  Chrome/Edge, Safari, Firefox, and webpack-era bundles that still surface a
 *  named ChunkLoadError. */
export function isChunkLoadError(error: unknown): boolean {
  const message = messageOf(error);
  if (!message) return false;
  return (
    /Failed to fetch dynamically imported module/i.test(message) ||
    /Importing a module script failed/i.test(message) ||
    /error loading dynamically imported module/i.test(message) ||
    /ChunkLoadError/i.test(message)
  );
}

/** Whether an automatic reload is still allowed for `pathname`: false once one
 *  was spent on this very address, and false whenever storage cannot answer. */
export function canAutoReload(pathname: string): boolean {
  try {
    return sessionStorage.getItem(RELOAD_KEY) !== pathname;
  } catch {
    return false;
  }
}

/** Records the reload for `pathname`; true only if the record stuck. A storage
 *  that reads but refuses writes (a full quota) would otherwise let every
 *  document of a loop reload again. */
export function noteAutoReload(pathname: string): boolean {
  try {
    sessionStorage.setItem(RELOAD_KEY, pathname);
    return sessionStorage.getItem(RELOAD_KEY) === pathname;
  } catch {
    return false;
  }
}

/** The success path: a route has rendered at `pathname`, so a reload spent on
 *  any other address is over. The address itself is never released here (see
 *  the head of this file). */
export function releaseAutoReload(pathname: string): void {
  try {
    const spentOn = sessionStorage.getItem(RELOAD_KEY);
    if (spentOn !== null && spentOn !== pathname) sessionStorage.removeItem(RELOAD_KEY);
  } catch {
    // No storage, no record: nothing was ever spent that could be released.
  }
}

/**
 * The error surface's half of the guard. `stale` says which copy to show;
 * `reloading` is true while the automatic reload is under way.
 *
 * The decision comes from pure reads, once at mount, so the render stays
 * side-effect free; the write and the reload happen in the effect, and the
 * reload only follows a write that stuck. Frozen at mount because the write
 * itself flips `canAutoReload`: a live read would swap the notice for the
 * manual page in the very render before the reload. React Router does NOT
 * remount the error element when one failed navigation leads to another, so
 * the caller keys its component by the location (RouteErrorBoundary); that
 * makes this once per failing navigation.
 */
export function useStaleChunkReload(error: unknown): { stale: boolean; reloading: boolean } {
  const { pathname } = useLocation();
  const stale = isChunkLoadError(error);
  const [reloading, setReloading] = useState(() => stale && canAutoReload(pathname));

  useEffect(() => {
    if (!reloading) return;
    if (noteAutoReload(pathname)) {
      window.location.reload();
      return;
    }
    // The record did not stick, so no reload follows: show the manual page
    // instead of a notice promising one. Deferred to a microtask because
    // react-hooks/set-state-in-effect bans the synchronous call; this is a
    // one-off fallback after a side effect failed, which only the effect can
    // learn.
    queueMicrotask(() => setReloading(false));
  }, [reloading, pathname]);

  return { stale, reloading };
}
