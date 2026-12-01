### Fixed

- **A lost "Complete" comment no longer fails a finished merge.** `impl-merge`
  posts it after the pull request is merged and the renders are promoted.
  When GitHub answered with an error, the step failed, the run ended red as
  if the pair were half live, and the issue close and the sync dispatch were
  skipped. It now warns and goes on, like the comment on a failed promotion.
