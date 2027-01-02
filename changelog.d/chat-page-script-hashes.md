### Changed

- **The interactive page of a JavaScript chart runs only its own scripts.**
  The content security policy of the page that the chat shows and offers as
  `plot.html` now names each of its scripts by a hash instead of allowing any
  inline script, so nothing that a label or a tooltip brings along as markup
  runs. The page also gives up browser functions that a chart never needs. All
  five JavaScript libraries draw and answer a hover as before, and the
  catalogue's own pages don't change. (#26660)
