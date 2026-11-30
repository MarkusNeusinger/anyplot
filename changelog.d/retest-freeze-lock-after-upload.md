### Fixed

- **A retest set's lock is written only after its upload is verified.**
  `review_retest freeze --execute --write-lock` wrote the lock first, so a
  failed or partial upload left a lock for renders that weren't public.
  `--write-lock` without `--execute` is refused now. (#15221)
