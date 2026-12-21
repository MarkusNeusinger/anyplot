### Changed

- **A missing chart type is no longer a reason to skip a plot.** The prompts
  for Chart.js, Highcharts, Makie, MUI X, plotnine and ggplot2 told the
  generator to return `NOT_FEASIBLE` or to fail when the library has no chart
  type for a plot, while the review scores a chart the file draws itself as a
  valid one without library-mastery points. The generator now computes the
  shapes (a projection, a layout, ribbons) and draws them, as marks of the
  library where that is possible. `NOT_FEASIBLE` is left for a plot whose
  primary value is interaction (#22826).
- **A live implementation below 50 points loses to any new version from 50
  up.** The regen gate kept a live file for a single listed regression even
  when that file was broken: a map with a cut-off title stayed at 0 points
  against versions with 76 and 87. Such a merge carries the reason code
  `score_floor`, and a repair round may follow it (#22826).
