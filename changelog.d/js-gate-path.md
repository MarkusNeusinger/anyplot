### Changed

- **The regen gate reads JavaScript adaptability records.** `regen_gate.py` and
  `adapt_record.py` accept JavaScript records across all five JavaScript
  libraries (`chartjs`, `d3`, `echarts`, `highcharts`, and `muix`) alongside
  Python, R, and Julia on the adapt route, the form path, the change-request
  path, and the adapt regression: a pass needs the static check and the
  perturbation smoke run, where a shape without a table passes on the static
  check alone, while unknown languages keep the `not_python` token. For
  JavaScript files, all three copies of `code_sha256` strip the `//` header
  blocks that `impl_header.replace_js_header` replaces while keeping `//#`
  directives in the order the writer leaves them in, so rewriting the header
  score cannot mark a staged JavaScript smoke run stale; Python, R, and Julia
  sources hash as before. JavaScript pairs take this path once the workflows
  run the JavaScript checks; until then they read `no_record` (#19881).
