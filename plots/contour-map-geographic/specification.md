# contour-map-geographic: Contour Lines on Geographic Map

## Description

A contour map overlays isolines (lines of equal value) onto a geographic basemap, visualizing continuous spatial data such as elevation, temperature, or atmospheric pressure across real-world coordinates. Unlike basic contour plots that use abstract x/y coordinates, this plot anchors contours to latitude/longitude positions with geographic context like coastlines, borders, or terrain. It combines the precision of isoline visualization with spatial awareness, making it ideal for meteorological, topographic, and environmental applications.

## Applications

- Topographic elevation maps showing terrain contours with labeled heights
- Weather maps displaying pressure systems (isobars) or temperature gradients (isotherms)
- Environmental monitoring showing pollution concentration or radiation levels across a region
- Oceanographic charts displaying water temperature or salinity isolines

## Data

- `lat` (numeric) - Latitude coordinates forming a regular grid (-90 to 90)
- `lon` (numeric) - Longitude coordinates forming a regular grid (-180 to 180)
- `value` (numeric) - Continuous variable at each grid point (elevation, temperature, pressure, etc.)
- Size: Grid of 20x20 to 100x100 points covering the geographic region of interest
- Example: Published elevation data or climate normals interpolated to a grid, or a field computed from the map itself, such as the distance to the nearest coast; never an invented field over a real region

## Notes

- Overlay smooth contour lines on a geographic basemap (coastlines, borders, or terrain) with the real outlines at their real coordinates; they may be simplified, never invented, so that no inland city lies in the sea and no place across the wrong border
- A field that exists only at sea, such as water temperature, stops at the coast, and contours of land elevation stop there too, unless the data also hold the depth of the sea
- The map isn't stretched sideways: in the middle of the map, a degree of longitude is drawn no longer than a degree of latitude, as in the usual map projections
- Label contour lines with values at appropriate intervals
- Support both line-only contours and optional filled contours between levels
- Use a sequential colormap (elevation, for example), or a diverging one where the field has a meaningful midpoint (temperature around 0 °C, or an anomaly around zero)
- Include a colorbar legend showing the value range
- Ensure contour intervals are meaningful for the data (e.g., 100m for elevation, 4mb for pressure)

## What a good version looks like

- A good version shows: smooth isolines that trace equal values of the gridded field at their latitude and longitude, overlaid on a basemap of real coastlines, borders or terrain that stays legible with them, as the Notes ask.
- A good version shows: contour levels at an interval that is meaningful for the data, as the Notes ask: round values in the variable's unit, evenly stepped unless the variable's range calls for another spacing.
- A good version shows: value labels on the contour lines at appropriate intervals, as the Notes ask, set along their lines and readable against the basemap, thinned where lines crowd.
- A good version shows: filled bands between levels, if drawn as the Notes allow, that match the line levels and have the same colors on the map as on the color bar, with coastlines and borders readable, for example drawn over the fill; a line-only version is equally valid.
- A good version shows: a sequential colormap, or a diverging one centered on the field's meaningful midpoint, and a color bar legend showing the value range, as the Notes ask, naming the variable and its unit.
- Expected, not a defect: closed loops around highs and lows, lines bunching where the field changes steeply and spreading where it is flat, lines that run off the map edge, and lines crossing borders and, for a field that covers land and sea such as air pressure, coastlines.
