### Fixed

- **The Highcharts guide no longer recommends a color axis that is not
  there.** `prompts/library/highcharts.md` told the generator to color points
  through `colorAxis` and, further down, forbade the add-on module that
  contains it. The core bundle ignores the option without an error, so a chart
  that followed the advice would have lost its point colors. No implementation
  did, but four reviews took a point from a chart for its hand-made color ramp.
  The guide now says that the option does not exist and gives the short helper
  that colors each point along the Imprint ramp. (#23104)
- **A gap in the data no longer gets a color from the guides' own example.**
  The Chart.js guide scaled values with `(v - lo) / (hi - lo)`, and JavaScript
  counts `null` as 0 there, so a missing value took the color of a real one. The
  Chart.js and Highcharts guides now check the value first, and a test holds
  both to it. (#23104)
