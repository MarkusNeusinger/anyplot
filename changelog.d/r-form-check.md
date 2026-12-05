### Added

- **An adaptable-code form check for R.** `agents/anyplot/code/profiles/r/form.py`
  checks the ggplot2 implementations over tree-sitter's R grammar with the
  Python checker's rule classes and `Record`, so one spec reads the same in
  both languages; on the catalogue it gives 7 pass, 305 fail and 13 excluded.
  It runs only as a report for now: the regeneration gate and the generator
  rule are unchanged until the owner decides how R regenerations use it
  (#18604).
