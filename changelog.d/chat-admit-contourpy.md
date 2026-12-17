### Changed

- **The chat accepts plots that compute their contours with contourpy.** The plotnine, altair, pygal and bokeh
  profiles of the chat's validator admit `contourpy` (the contour generator, its enums and converters), so five
  catalogue pairs it refused for that import alone become eligible: contour-basic, contour-decision-boundary and
  ternary-density in plotnine, contour-density in pygal and stereonet-equal-area in altair. A walk of contourpy 1.3.3
  found only array computation outside `contourpy.util`, whose test renderers save files and open windows; that
  package stays refused as an import and as an attribute.
