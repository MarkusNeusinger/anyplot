### Fixed

- **The raw page of an interactive chart shows its special characters.** The
  page behind "Open raw HTML" was served without a charset. Lets-plot writes
  none into its file, and neither do ten pygal files that build their own page,
  so the title read "Â·" for "·" and a sharp sign in a chord name turned into
  three stray letters. `impl-generate`, `impl-repair`, and the manual
  `scripts/migrate_render_and_upload.py` now upload every interactive page as
  `text/html; charset=utf-8`. The detail page on the site was never affected.
  (#23802)
