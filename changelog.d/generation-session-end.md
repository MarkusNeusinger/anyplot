### Added

- **A generation says how its session ended.** A session that ended without a
  push failed the run, and nothing said whether it had changed nothing, stopped
  halfway or failed to push. `impl-generate.yml` now prints one `session-end`
  line per session (`session_end.py`): pushed, commits, the file against the
  base, the renders, the turns, the last tool and the last words. (#15233)
