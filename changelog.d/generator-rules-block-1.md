### Changed

- **A commit no longer reports a claims check that nothing proves.** The
  `Claims self-check:` line is gone from the generate prompt, with its
  examples. The check stays: the session still recomputes what the plot
  claims and fixes what fails. Of 145 sessions read, 85 mentioned the check
  at their end, and at least 41 of those said that the "pass" in the line
  stood for no computation; no step of the pipeline read it. (#15654)

### Fixed

- **lets-plot panels lose the dark frame nobody asked for.** The library
  prompt's own theme example gave `panel_background` a fill and no stroke,
  and lets-plot then draws its default one on all four sides, under every
  theme; 171 of 325 files carry that line. The example now sets `size=0`
  (hiding the stroke in the page color would paint over the axis lines), and
  the generator's contract self-check flags the bare form as
  `letsplot-panel-frame`, so a regeneration fixes it. A file that sets a
  stroke on purpose is left alone. (#15654)
- **The Highcharts prompt names two defaults that broke live charts.** A
  value axis ends on a tick, which moved limits outward and cut off the last
  row of a chart with its own tick positions, and stacks grow from the last
  series up, which put confidence and percentile bands at the wrong height
  and load layers upside down. (#15654)
