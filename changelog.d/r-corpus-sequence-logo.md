### Fixed

- **The unit tests pass again after last night's regenerations.** Eight tests
  failed on every code pull request, though the code was fine. Seven used the
  grouped bar chart's matplotlib file as their example of a plot without the
  adaptable form, and the Python run has just converted that file; they now
  read the file as it was before its conversion, a copy the tests already
  keep. The eighth reads every R plot: the R sequence logo now draws its
  letters with a font package that the chat does not allow, so the chat
  declines that one file, as it does for a few map plots, and the test lists
  it with its reason. (#17225)
