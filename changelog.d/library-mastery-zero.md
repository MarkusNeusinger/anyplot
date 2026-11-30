### Changed

- **A chart its library didn't draw gets 0 of 10 for library mastery, and
  nothing else is lowered.** The cap of 79 is gone: it would have put nine of
  ten such files on the same score, and a visitor couldn't tell why. The other
  90 points say how good the chart is, and the points shown add up to the score
  as on any plot. The same holds for a chart whose main content another library
  draws, such as matplotlib in a seaborn file; matplotlib beside a seaborn chart
  costs nothing. The workflow takes the points off the score and off the
  checklist (`route-score`), and the regen gate compares both files without
  them. (#15218)
- **The quality tab says "Library mastery 0 of 10" and why.** The stored review
  carries the reason as `drawn_by_file`. (#15218)
- **Every review that gives library-mastery points says who drew the data.** The
  answer was required from 80 points on; now it's required wherever those
  points are given, also in the re-score of the live file. (#15218)
