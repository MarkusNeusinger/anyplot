### Fixed

- **The smoke run no longer takes a CI runner down or fails correct code on its
  own tables.** The pipeline's perturbation smoke run tries each plot's code on
  changed copies of its example data. One plot, a mel spectrogram, got its
  filter-bank count scaled from 128 to 128,100 with the rest of the numbers,
  needed 15 GB of memory, and the runner stopped the generation step, so no
  pull request opened. Now a number repeated on every row is kept as a
  parameter, and each execution stops above 3 GB with an error that names the
  measured memory. Columns that hold the same values, such as a link's source
  and target group, are renamed and extended together, so a network's groups
  no longer pass the eight colors in the larger table. A renamed column title
  that contains a word of the example's categories no longer counts as a
  stale label. (#18674)
