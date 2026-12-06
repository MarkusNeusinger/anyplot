### Changed

- **The regen gate reads R adaptability records.** `regen_gate.py` and
  `adapt_record.py` take an R record as they take a Python one, on the adapt
  route, the form path, the change-request path and the adapt regression: a
  pass needs the static check and the perturbation smoke run, as in Python,
  where a shape without a table passes on the static check alone; Julia and
  JavaScript stay `not_python`. The three copies of
  `code_sha256` also drop a leading block of R `#'` header lines, so the
  header the review rewrites cannot make a staged R smoke run stale. R pairs
  take this path once the workflows run the R checks; until then they read
  `no_record` (#18675).
