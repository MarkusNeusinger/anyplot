### Changed

- **The regen gate reads Julia adaptability records.** `regen_gate.py` and
  `adapt_record.py` accept a Julia record alongside Python and R on the adapt
  route, the form path, the change-request path, and the adapt regression: a
  pass needs the static check and the perturbation smoke run, where a shape
  without a table passes on the static check alone, while JavaScript stays
  `not_python`. All three copies of `code_sha256` also strip a leading
  `# anyplot.ai` comment block matching `impl-review`'s Julia header rewrite, so
  rewriting the header score cannot mark a staged Julia smoke run stale while
  leaving Python and R hashes unchanged. Julia pairs take this path once the
  workflows run the Julia checks; until then they read `no_record`.
