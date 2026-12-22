### Added

- **Each library of a new plot type shows its own example.** A first
  implementation gets a letter (`core/example_letter.py`), and the subject of
  its example data starts with it; the 15 libraries of a plot type have 15
  different letters. The runs of a plot type can't see each other, and with the
  same prompt most of them chose the same example: in a random sample of 40
  plot types, the largest group that shared one covered 10 of 15 libraries in
  the median. The prompt also contradicted itself, because one line said to use
  the spec's example and another to pick a subject freely; the spec's example
  now only shows the shape and the size of the data. Existing implementations
  keep their subject, and no spec needs a list of topics. (#22964)

### Fixed

- **A change request also reaches a first implementation.** The hint waited in a
  file that the prompt described for regenerations only, and four of five first
  implementations ignored it. The prompt now names it as a variable of the run.
  (#22964)
