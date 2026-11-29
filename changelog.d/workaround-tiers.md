### Added

- **The review asks whether the library drew the chart.** A new script,
  `draw_route.py`, reads from the source which series hold data and which
  marks a file draws itself, and hands the reviewer the counts. A pygal file
  in which no series holds data and which draws its own marks scores 0 (AR-06);
  28 of the 325 live pygal files draw that way. A chart the reviewer judges to
  be drawn around its library, through its internals or into its finished
  output, gets LM-01 and LM-02 at 1 and at most 55 points. A small extra of
  that kind earns no library-mastery point and costs none. A documented
  extension point is a public call, also beside an empty series.
- **A plot that is built in every library is exempt from all of it.** Each
  review first names the libraries with a chart type made for the plot
  (`review_route.json`). With fewer than two, as for a maze, a chessboard, or
  packed circles, the plot is a built one and can score as high as any other.
  No list names these specs, and a missing answer counts as built.
- **The regen gate replaces a workaround by a chart the library draws.** The
  native route carries such a regeneration on its own, and the criterion floor
  doesn't hold against a workaround; the score tolerance and the regression
  rule still do. A regeneration that hands its library no data never replaces
  the live file (`not_feasible`).

### Changed

- **"No credit for a class" goes by the route, not by the class.** Calls that
  only a library's internals reach, such as pygal's `svg.node(...)`, earn no
  library-mastery point inside a class or outside one. Reviews had credited
  them although the class itself earned nothing.
- **The pygal prompt lists every native chart type.** It names the charts
  pygal still draws itself without a type of their own (a heatmap as stacked
  bars of equal length, floating bars on a transparent offset) and says what it
  doesn't draw. The list had named 7 of the 24.
- **The retest harness is version 3.** Every cell's session finds the
  drawing-route note, so a baseline recorded on version 2 can't be compared.
