# A commit reports no check that the pipeline can't prove

- Date: 2026-12-01
- Proposed: since 2026-11-26 every generated commit carried a line saying how many of the plot's own claims
  had been recomputed ([the decision](2026-11-26-the-generator-checks-its-mandates-and-its-claims.md)). The
  closing messages of 145 sessions of a regeneration run showed what stood behind it: 85 mentioned the check,
  and at least 41 of those said that a "pass" had been written without a computation. Nothing in the pipeline
  read the line. The proposal, from a second opinion by two other models: the line counts only when a pipeline
  step proves the computation, and otherwise it goes.
- Decided: yes to that. No step proves the computation today, so the line goes, with the numbers in its examples
  that sessions had copied. The check itself stays in the generator's instructions. He gave no reason of his own.
- Where: #15650
