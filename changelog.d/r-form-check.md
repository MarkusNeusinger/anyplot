### Added

- **Static adaptable-code form check for R (`agents/anyplot/code/profiles/r/form.py`).**
  Checks ggplot2 catalogue implementations over tree-sitter's R grammar against
  the shared `Record` and `CQ-01` defect grammar (`layout`, `columns`,
  `interface`, `column-literal`, `df-comparison`, `palette`, and advisory
  literal classes) as a standalone, record-only catalogue report, leaving the
  regeneration gate and the generator rule unchanged.
