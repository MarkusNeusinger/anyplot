### Changed

- **The regen gate and adapt record accept R implementations.** `regen_gate.py`
  now reads Python and R adaptability records (`ADAPT_LANGUAGES`) across the
  adapt route, the form path, the change-request path, and adapt regressions,
  requiring both the static check and the perturbation smoke run for a pass while
  keeping Julia and JavaScript as `not_python`. `core.smoke_run.code_sha256` and
  `adapt_record.code_sha256` also strip a consecutive leading block of R `#'`
  header lines so review header rewrites do not mark staged R smoke runs stale.
