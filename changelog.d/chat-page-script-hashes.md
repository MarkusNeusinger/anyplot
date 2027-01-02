### Changed

- **The interactive page of a JavaScript chart runs only its own scripts.**
  The page that the chat shows and offers as `plot.html` allowed every inline
  script. Its content security policy now names each script of the page by a
  hash, so nothing that a label or a tooltip brings along as markup can run.
  The page also gives up the browser's peer connections, which a chart never
  needs and a policy can't rule out. All five JavaScript libraries draw and
  answer a hover as before, and the catalogue's own pages don't change.
