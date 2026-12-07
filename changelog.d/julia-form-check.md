### Added

- **An adaptable-code form check for Julia.** `agents/anyplot/code/profiles/julia/form.py`
  checks the Makie implementations over tree-sitter's Julia grammar with the
  Python and R checkers' rule classes and `Record`, stamped with its own
  `JULIA_CHECKER_VERSION`; on the catalogue it gives 9 pass, 303 fail, and 13
  excluded. It runs only as a report for now: the regeneration gate, the
  workflows, and the generator rule are unchanged, and Julia records still read
  `not_python` in the gate (#19123).
