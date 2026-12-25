### Changed

- **The pygal guide names two traps that gave wrong lines and blank pages.**
  pygal joins separate pieces of one series into a single line unless
  `allow_interruptions=True` is set, so three live charts show links that are
  not in their data. Its SVG has no width of its own, so 14 live interactive
  pages that wrap it in a flex container stay blank. The guide now says what
  happens and which setting avoids it; the pictures themselves are repaired
  one by one. (#23985)
