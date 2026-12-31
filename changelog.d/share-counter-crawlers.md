### Fixed

- **Two site crawlers no longer count as shared links.** Outbrain and Moz's
  Rogerbot fetch a page for their own service, so a fetch of theirs is now
  `other`. A third name, ShowyouBot, never counted, because it holds the name
  of a known crawler; it is gone from the list, and a test keeps that from
  happening again (#24800).
- **The reload guard's first test no longer fails by chance.** It read the
  browser's storage before the component's effect had run, which turned the
  frontend checks of unrelated pull requests red now and then. It waits for
  the result now (#24800).
