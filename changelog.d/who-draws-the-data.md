### Added

- **A score of 80 or more means that the library drew the chart.** Every
  review now answers who draws a file's data, the library or the file itself,
  and writes the answer to `review_route.json`. A file that draws its data
  itself, through a plugin, a renderer, a layer of its own, internals, or the
  finished output, gets LM-01 at most 2, LM-02 at most 1, and at most 79
  points, and so does one that doesn't use its library. The workflow puts the
  cap on the score, whatever the review typed. The question is asked of the
  file, so no plot is exempt and no list names any. A small extra the file
  draws earns no library-mastery point and costs none.
- **`draw_route.py` reads from the source who draws the data.** For Python it
  hands the reviewer the counts, and it decides the unmistakable cases, which
  no review overrules: a pygal file in which no series holds data, and a file
  that never uses its library (28 pygal and 41 seaborn files of the catalogue).
- **The regen gate replaces a chart the file draws itself by one its library
  draws.** The native route carries such a regeneration on its own, and the
  criterion floor doesn't hold against such a live file; the score tolerance
  and the regression rule still do. The other way round nothing passes
  (`route_regression`).

### Changed

- **A file that doesn't use its library is capped instead of rejected.** AR-05
  was a score of 0 on paper that no workflow enforced.
- **"No credit for a class" goes by the route, not by the class.** Calls that
  only a library's internals reach, such as pygal's `svg.node(...)`, earn no
  library-mastery point inside a class or outside one. Reviews had credited
  them although the class itself earned nothing.
- **The pygal prompt lists every native chart type.** It names the charts
  pygal still draws itself without a type of their own (a heatmap as stacked
  bars of equal length, floating bars on a transparent offset) and says what it
  doesn't draw. The list had named 7 of the 24.
- **The retest harness is version 3.** Every cell's session finds the
  drawing-route note, so a baseline recorded on version 2 can't be compared. A
  cell's record holds the review's answer on who draws the data.
