### Fixed

- **The raw page of a lets-plot chart shows its special characters.** The page
  behind "Open raw HTML" was served without a charset, and lets-plot writes
  none into the file, so the title read "Â·" for "·" and a sharp sign in a
  chord name turned into three stray letters. `impl-generate` and
  `impl-repair` now upload every interactive page as
  `text/html; charset=utf-8`. The detail page on the site was never affected.
  (#23802)
