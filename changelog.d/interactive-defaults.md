### Changed

- **Five library guides name the defaults that kept causing the same defect.**
  The checks of new plot types found the same slips again and again: ECharts
  draws scatter symbols at 80 % opacity, so the brand green looks pale and
  lines shine through; a Chart.js point shrinks under the pointer; a Bokeh hover
  shows `???` on areas and guide lines; lets-plot opens one box of bare numbers
  per layer; and pygal prints raw floats. Each guide now says what the default
  does and which setting avoids it.
