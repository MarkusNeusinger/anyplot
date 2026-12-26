# radar-multi: Multi-Series Radar Chart

## Description

A multi-series radar chart overlays multiple data polygons on shared axes radiating from a center point, enabling direct comparison across several entities or categories. Each series is rendered as a distinct colored polygon, making it easy to identify relative strengths and weaknesses at a glance. This visualization excels at comparative analysis where multiple subjects are evaluated across the same set of metrics.

## Applications

- Product feature comparison showing how competing products score across attributes like quality, durability, and support
- Comparing the sensory profile of several foods or drinks, with the mean intensity a tasting panel gave each attribute
- Comparing neighborhoods, schools or parks across the criteria of one survey
- Business competitor analysis across key performance indicators such as customer satisfaction, delivery speed and innovation, rated on one scale

## Data

- `category` (string) - axis labels representing different variables/dimensions being compared
- `value` (numeric) - values for each axis per series (0-100 scale recommended for clarity)
- `series` (string) - identifier for each data series (e.g., the name of a product, place or team)
- Size: 5-8 axes, 2-5 series for optimal comparison clarity

## Notes

- The outline of each series can be followed all the way around, also through the fill of another series; a light fill is optional, and with three or more series outlines alone are often clearer
- Assign distinct, contrasting colors to each series for easy differentiation
- Include a legend identifying each series by color
- Add gridlines at regular intervals (e.g., 20, 40, 60, 80, 100) for value reference, each value on or right beside its own ring, so that nobody reads it as the value of the next one
- Label each axis clearly at the outer edge
- In example data that rates products, places, teams or companies, a high value is good on every axis, and the names say so: "Value for money" rather than "Price"
- Close each polygon by connecting the last point back to the first

## What a good version looks like

- A good version shows: one axis spoke per variable, the spokes evenly spaced around a common center and shared by all series on one value scale, each labeled at its outer end, as the Notes ask.
- A good version shows: one polygon per series, its vertices on the spokes at that series' values, closed by joining the last point back to the first, as the Notes ask, and never smoothed past its vertices.
- A good version shows: every outline readable all the way around where polygons overlap, as the Notes ask. Fills are optional; where they are drawn, they are light enough that the outlines, the gridlines and their values can be made out through them.
- A good version shows: a distinct, contrasting color per series, distinguishable in both themes, and a legend naming each series by its color, as the Notes ask.
- A good version shows: gridlines at regular value intervals, as the Notes ask, drawn as rings or polygons lighter than the data, with their values printed, each nearer to its own ring than to any other, and no further ring beyond the last value of the scale.
- Expected, not a defect: overlapping polygons and crossing outlines, vertices that nearly coincide where series score alike, a polygon lying wholly inside another, and shapes and enclosed areas that depend on the order of the axes.
