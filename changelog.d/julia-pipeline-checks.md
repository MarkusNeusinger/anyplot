### Changed

- **The pipeline runs the adaptable-code checks on Julia files.** impl-generate
  prepares the Julia form check and the Julia smoke run in a venv of the
  `r-checks` dependency group, whose packages serve both languages, and the
  generator runs them as its Step 3c self-check, as it does for Python and R.
  After the session, impl-generate runs the smoke run and, on a regeneration,
  the render pair from a fresh copy of the workflow's ref, with the ref's
  Julia project. impl-review runs the form check itself in the same slim
  tree-sitter venv as R, so the regen gate gets Julia records and an identical
  Julia conversion can open the adapt route. Julia regenerations now convert
  their data code, as Python and R ones do; JavaScript keeps its own. The
  Makie library prompt says how a file keeps drawing with a missing cell and
  with more groups than the palette has colours (#19263).
- **CI runs the Julia checks' tests with Julia in a job of its own.** "Run Julia
  Tests" sets up Julia and the committed Manifest and sets
  `ANYPLOT_REQUIRE_JULIA=1`, and it runs only when a change touches what those
  tests exercise, so other pull requests pay nothing for Julia's start-up
  (#19263).
