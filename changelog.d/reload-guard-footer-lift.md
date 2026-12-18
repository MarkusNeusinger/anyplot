### Fixed

- **The stale-chunk reload guard fails closed and heals again after the next deploy.** The route error page reloads by
  itself once per address instead of once per tab: where sessionStorage throws or a write does not stick it no longer
  reloads at all (it used to reload on every chunk error, a possible endless loop), and once a page renders at another
  address the record is released, so the tab recovers from later deploys too. Ported from kurrentschrift. (#22689)
- **The floating corner buttons find a footer that mounts late.** `useFooterLift` looked up the footer once on mount and
  gave up if it was not there yet; it now looks up the last `<footer>` on every measurement. Ported from kurrentschrift. (#22689)
