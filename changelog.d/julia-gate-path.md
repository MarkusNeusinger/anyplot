### Changed

- **The regen gate reads Julia adaptability records.** `regen_gate.py` and
  `adapt_record.py` accept a Julia record alongside Python and R on the adapt
  route, the form path, the change-request path, and the adapt regression: a
  pass needs the static check and the perturbation smoke run, where a shape
  without a table passes on the static check alone, while JavaScript stays
  `not_python`. All three copies of `code_sha256` take the file's language and,
  for Julia, strip the leading run of comment lines that impl-review's header
  writer replaces, so rewriting the header score cannot mark a staged Julia
  smoke run stale; Python and R sources hash as before, also when a generated
  one opens with the same `# anyplot.ai` lines. Julia pairs take this path once
  the workflows run the Julia checks; until then they read `no_record` (#19244).
