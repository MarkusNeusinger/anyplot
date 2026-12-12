### Changed

- **The pipeline runs the adaptable-code checks on JavaScript files.**
  impl-generate prepares the JavaScript form check and the JavaScript smoke run
  in a venv of the `r-checks` dependency group, from a bare tree of the
  workflow's ref that carries its `automation/js-render/render.mjs` and links
  to the packages the implementation's own render uses, and the generator runs
  them as its Step 3c self-check for all five libraries, as it does for Python,
  R and Julia. After the session, impl-generate runs the smoke run and, on a
  regeneration, the render pair from a fresh copy of the workflow's ref.
  impl-review runs the form check itself in the same slim tree-sitter venv, so
  the regen gate gets JavaScript records. JavaScript regenerations now convert
  their data code, as Python, R and Julia ones do, and the convention and the
  five library prompts state the JavaScript data rules: dates as ISO strings,
  absent values as `null`, and every time axis in UTC. The contract self-check
  points a regeneration's `data-block` line at Step 3c in every language
  (#19893).
- **CI runs the JavaScript checks' tests with Node and Chromium in a job of
  their own.** "Run JavaScript Tests" installs the toolchain impl-generate
  uses, sets `ANYPLOT_REQUIRE_NODE=1`, and runs only when a change touches what
  those tests exercise (#19893).
