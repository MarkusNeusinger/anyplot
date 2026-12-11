### Added

- **Static adaptable-code form checker for JavaScript.**
  `agents/anyplot/code/profiles/javascript/form.py` checks all five JavaScript
  catalogue libraries (`chartjs`, `d3`, `echarts`, and `highcharts` under
  tree-sitter's JavaScript grammar, and `muix` under its TSX grammar) against
  the adaptable-code convention (`layout`, `columns`, `interface`,
  `column-literal`, `df-comparison`, `palette`, and the advisory literal rules),
  including record-level `Date`, epoch-millisecond, naive-timestamp, and
  non-`null` absent-value checks, and reports per-library and total tables as a
  record-only CLI (`python -m agents.anyplot.code.profiles.javascript.form`).
  On today's catalogue 176 of the 312 MUI X files it checks pass, and 2 of the
  1,243 files it checks in the other four libraries (map specs are excluded)
  (#19880).
