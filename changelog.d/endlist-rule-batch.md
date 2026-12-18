### Changed

- **Generator and review rules from the cross-language end list.** One batch
  of rule changes for the plot pipeline. A label on a coloured fill now
  takes whichever of the theme's two inks contrasts more with the fill as
  drawn, never the fill's own hue. Marks coloured by a ramp stay opaque at
  every density, and the rubric's alpha table no longer asks them for transparency. A coarse default
  tick step is refined from the data's range instead of typed. The review now
  tests that neighbouring steps of an ordered ramp read as two colours, the
  generator turns a ramp's mapping where the small values carry the message,
  and sample data may use real technical terms but no real brands, teams or
  companies with invented numbers. One joint review retest measures the rubric
  part.

### Fixed

- **The plotnine and lets-plot prompts stated the wrong unit for text
  size.** Both said `geom_text(size=N)` is in millimetres. plotnine takes
  points and lets-plot 4.11 draws about 2·N px, so files that followed the
  rule printed annotations far below their tick labels. The prompts now give
  the measured unit and a starting size at the tick-label reference.
