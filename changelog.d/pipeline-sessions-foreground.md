### Fixed

- **Pipeline sessions no longer wait on background work.** The Claude
  sessions that generate, repair and review an implementation run with
  background tasks off and without the Monitor tool. Two generations had
  started a background check, ended their turn to wait for it, and were cut
  off with nothing pushed; a long command now runs in the foreground with its
  own timeout. (#18608)
