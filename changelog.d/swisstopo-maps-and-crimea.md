### Changed

- **Maps may use the Swiss national map as a basemap.** The table of permitted
  tile sources in `prompts/plot-generator.md` now holds swisstopo's gray and
  color maps beside USGS and NASA, so a map with streets or trails no longer
  has to lie in the US. The service is free, needs no key, and asks for a
  credit, which the rule makes part of the plot. (#25191)
- **Every country map draws Crimea as part of Ukraine.** Natural Earth's files
  give it to Russia at all three scales, so each generated map took over that
  view or left the peninsula out. The rule names the part of the shape to move,
  the same in all three files. (#25191)
