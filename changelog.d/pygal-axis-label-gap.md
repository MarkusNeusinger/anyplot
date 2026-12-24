### Changed

- **The pygal guide says how to keep axis labels clear of the axis line.** pygal
  leaves only a few pixels under the plot, so at the catalogue's text size the
  axis line ran through the tops of the digits. The guide now names style rules
  that move the labels in the PNG and in the HTML, instead of the SVG filter
  that the agent chat refuses and that kept better pictures from being merged.
  It also says that pygal draws lines and fills translucent by default, which
  made their colors differ from the palette. (#23715)
