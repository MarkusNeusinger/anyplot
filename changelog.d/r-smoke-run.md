### Added

- **A perturbation smoke run for R implementations.**
  `agents/anyplot/code/profiles/r/smoke.py` runs an R file's data block once,
  swaps its sample for the perturbed tables of `core.perturbation` the way the
  chat hands a table to R (the canonical `data.csv` and the R loader's read),
  renames the `# role:` column constants, and renders both themes, with the
  records and exit codes of `core.smoke_run`. Of the 7 catalogue files that pass
  the static R check, 4 pass and 3 fail on real adaptability defects: a manual
  colour scale capped at the palette's eight colours, and `max()` without
  `na.rm` on a column with a missing value. It runs as a library and CLI until
  the workflows wire it in (#18673).
