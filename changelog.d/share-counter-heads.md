### Fixed

- **The shared-links number counts only fetches that take the image.** A
  `HEAD` request for a preview image was counted like a share, because the API
  answers it through the `GET` route. The middleware now marks such a request
  and the counter skips it. Outbrain and Moz's Rogerbot no longer count as
  shares either: both crawl for their own service. A third name, ShowyouBot,
  never counted, because it holds the name of a known crawler; it is gone from
  the list, and a test keeps that from happening again (#24800).
- **The reload guard's first test no longer fails by chance.** It read the
  browser's storage before the component's effect had run, which turned the
  frontend checks of unrelated pull requests red now and then. It waits for
  the result now (#24800).
