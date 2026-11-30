### Fixed

- **A retest set's lock is written only after its upload is verified.**
  `review_retest freeze --execute --write-lock` wrote the lock first, so a
  failed or partial upload left a lock for renders that weren't public.
  `--write-lock` is refused now without `--execute` and when the lock already
  exists. (#15221)
