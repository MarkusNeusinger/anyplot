### Fixed

- **The Highcharts guide no longer recommends a color axis that is not
  there.** `prompts/library/highcharts.md` told the generator to color points
  through `colorAxis` and, further down, forbade the add-on module that
  contains it. The core bundle ignores the option without an error, so a chart
  that followed the advice would have lost its point colors. No implementation
  did, but four reviews took a point from a chart for its hand-made color ramp.
  The guide now says that the option does not exist and gives the short helper that
  colors each point along the Imprint ramp. (#23104)
