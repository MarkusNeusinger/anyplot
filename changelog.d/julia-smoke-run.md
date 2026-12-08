### Added

- **A perturbation smoke run for Julia implementations.**
  `agents/anyplot/code/profiles/julia/smoke.py` runs a Makie file's data block
  once, swaps its sample for the perturbed tables of `core.perturbation` the
  way the chat hands a table to Julia (the canonical `data.csv` and the Julia
  loader's typed `CSV.read`), renames the `# role:` column constants, and
  renders both themes, with the records, `pair` comparison, `selfcheck`, and
  exit codes of `core.smoke_run` and the R harness. Because a fresh Julia
  process takes seconds to load `CairoMakie`, `DataFrames`, and `CSV`, all
  tasks of one source run in a single worker process with `Makie.set_theme!()`
  and fresh module evaluation between tasks, restarting the worker after a
  timeout or crash, while `pair` isolates its two sources in separate worker
  processes. All 4 catalogue table files that pass the static Julia check render
  byte-identically to a fresh Julia process in `pair` and fail `run` in 20 to
  27 seconds on real adaptability defects (palette indexing past eight groups
  and unhandled `Missing` values). It ships as a library and CLI prior to
  workflow integration (#19251).
