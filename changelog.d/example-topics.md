### Added

- **Each library of a new plot type shows its own example.** The spec now names
  one topic per library (`example_topics` in `specification.yaml`), and
  `impl-generate.yml` puts it into the prompt of a first implementation. The
  runs of a spec can't see each other, and with the same prompt most of them
  chose the same example: in a random sample of 40 plot types, the largest
  group that shared one covered 10 of 15 libraries in the median. The prompt
  also contradicted itself, because one line said to use the spec's example and
  another to pick a topic freely; the spec's example now only shows the shape
  and the size of the data. Existing implementations keep their topic.

### Fixed

- **A change request also reaches a first implementation.** The hint waited in a
  file that the prompt described for regenerations only, and some first
  implementations ignored it. The prompt now names it as a variable of the run.
