### Added

- **A perturbation smoke run for R implementations.**
  `agents/anyplot/code/profiles/r/smoke.py` probes a ggplot2 implementation's
  sample `df` in base R, builds the perturbed tables with `core.perturbation`,
  writes each as canonical `data.csv` for `readr::read_csv` with its `# role:`
  column constants renamed, and runs `Rscript` across themes with `run`, `pair`,
  and `selfcheck` matching `core.smoke_run`'s records and exit codes; on the 7
  catalogue files that pass the static R check locally, 4 pass every binding
  table and 3 surface real data-coupling defects. It ships as a library and CLI
  first, before the workflows and regeneration gate wire it in.
