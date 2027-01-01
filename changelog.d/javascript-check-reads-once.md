### Changed

- **Agent chat: the check of JavaScript plots is faster.** The check
  repeated work that it had already done. It now does that work once per file,
  so a normal catalogue plot passes the check in well under a second. What the
  check accepts and refuses is unchanged: the old and the new version agree on
  every JavaScript implementation in the catalogue (#24047).
