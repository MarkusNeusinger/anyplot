### Added

- **A score of 80 or more means that the library drew the chart.** Every
  review now answers who draws a file's data, the library or the file itself,
  and writes the answer to `review_route.json`. A file that draws its data
  itself, through a plugin, a renderer, a layer of its own, internals, or the
  finished output, gets LM-01 at most 2, LM-02 at most 1, and at most 79
  points, and so does one that doesn't use its library. The workflow puts the
  cap on the score, whatever the review typed. The question is asked of the
  file, so no plot is exempt and no list names any. A small extra the file
  draws earns no library-mastery point and costs none. (#15207)
- **`draw_route.py` reads from the source who draws the data.** It hands the
  reviewer the counts, and it decides the unmistakable cases, which no review
  overrules: no series of the file holds data (pygal, plotly, Chart.js,
  Highcharts, ECharts, MUI X), or the file never uses its library (all 15). It
  names 245 of the 4,863 live files. (#15207)
- **A reduced score says from what, and why.** The stored review carries
  `score_cap`, and the quality tab says under the score "Reduced from 86 to 79"
  with the reason. The first number is the sum of the points, which are shown
  as on every other plot. (#15207)
- **A review at 80 or more has to say who drew the data.** Where the source
  doesn't answer and the review doesn't either, it counts as missing output and
  runs once more. (#15207)
- **The regen gate replaces a chart the file draws itself by one its library
  draws.** The native route carries such a regeneration on its own, and the
  criterion floor doesn't hold against such a live file; the score tolerance
  and the regression rule still do. The other way round nothing passes
  (`route_regression`). (#15207)

### Changed

- **A file that doesn't use its library is capped instead of rejected.** AR-05
  was a score of 0 on paper that no workflow enforced. (#15207)
- **"No credit for a class" goes by the route, not by the class.** Calls that
  only a library's internals reach, such as pygal's `svg.node(...)`, earn no
  library-mastery point inside a class or outside one. Reviews had credited
  them although the class itself earned nothing. (#15207)
- **The pygal prompt lists every native chart type.** It names the charts
  pygal still draws itself without a type of their own (a heatmap as stacked
  bars of equal length, floating bars on a transparent offset) and says what it
  doesn't draw. The list had named 7 of the 24. (#15207)
- **The retest harness is version 3.** Every cell's session finds the
  drawing-route note, so a baseline recorded on version 2 can't be compared. A
  cell's record holds the review's answer on who draws the data. (#15207)
