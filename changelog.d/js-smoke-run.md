### Added

- **Perturbation smoke run for JavaScript implementations.**
  `agents/anyplot/code/profiles/javascript/smoke.py` and its blank-page probe
  (`probe.mjs`) run a JavaScript or MUI X TSX file's head and `// Data` block
  once in Chromium with `automation/js-render/render.mjs`'s page setup, check
  every cell and row of `data` in the page before serialization, derive the
  perturbed tables of `core.perturbation`, serialize each table through the
  chat's canonical `data.csv` and `typed_json` entry path (`ANYPLOT_DATA_JSON`
  with `const data = window.ANYPLOT_DATA;`), rewrite every `// role:` constant,
  and render both themes in fresh `render.mjs` processes under `TZ=UTC`
  (requiring exit 0, zero console errors, and a valid canvas PNG), plus a
  binding `"zone"` check comparing the unmodified source rendered under
  `TZ=UTC` and `TZ=America/New_York`, with the records, `pair` comparison,
  `selfcheck`, and exit codes of `core.smoke_run`, R, and Julia. It ships as a
  library and CLI (`python -m agents.anyplot.code.profiles.javascript.smoke`)
  prior to workflow integration (#19892).
