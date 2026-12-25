# rose-basic: Basic Rose Chart

## Description

A rose chart (also called Nightingale or coxcomb diagram) displays categorical data in a circular format where segments are arranged around the center like pie slices, but with radius proportional to the value rather than angle. This visualization excels at showing cyclical or directional patterns where the circular arrangement has natural meaning. The circle shows at a glance where a cycle peaks, where it is low and how its end joins its beginning; close values are easier to compare in a bar chart.

## Applications

- Visualizing sales, visitor numbers, or other data with natural 12-month cycles
- Showing how often something points or moves in each compass direction
- Comparing day-of-week patterns like customer visits, social media engagement, or energy consumption
- Showing hourly distributions where the circular clock face arrangement aids interpretation

## Data

- `category` (categorical) - Angular positions representing periodic categories (e.g., months, directions, hours)
- `value` (numeric) - Determines segment radius; larger values extend further from center
- Size: 4-24 categories that together cover one full cycle (for example 7 weekdays, 8 compass directions, 12 months or 24 hours)
- Example: One amount or count for each part of a cycle, with a clear high and a clear low

## Notes

- Wedge radius is proportional to the value and starts at zero in the center, without a hole, so that evenly spaced rings read like an axis; the cost is that wedge area overstates large values, because twice the value fills four times the area
- Categories keep their natural circular order where they have one (months, compass directions, hours), and a category with a value of zero keeps its label and an empty sector
- Use one color for all wedges, or a sequential ramp that follows the value and needs no color key; give each category its own color only if no two categories have to share one
- Categories run clockwise, as on a clock or compass, typically from the top (12 o'clock); compass directions have north centered at the top
- Circular gridlines carry value labels at the rings; the title, a subtitle or a scale title names what the value measures or counts, and its unit, if it has one, stands there or at the ring labels

## What a good version looks like

- A good version shows: one wedge per category, all wedges of the same angle and together filling the circle, each reaching from the center, with no hole in the middle, to a radius proportional to its value (radius, not area, as the Notes ask) on a radial scale that starts at zero.
- A good version shows: the categories in their natural circular order, running clockwise as on a clock or compass, each labeled at its wedge, with the first one typically at the top: centered there, as north always is, or starting there.
- A good version shows: circular gridlines, fainter than the wedges but visible in both themes, with value labels at the rings, best beside the wedges and never over a wedge's outer edge. The title, a subtitle or a scale title names what the value measures or counts; a unit alone does not.
- A good version shows: one consistent color scheme: a single color, a ramp that follows the value, or one color per category if no two share a color. No wedge fades into the page in either theme, and a narrow gap, a thin separator or the colors tell neighbors apart.
- A good version shows: the basic variant's single value per category: no stacked or subdivided wedges, second series, reference or mean lines or rings, highlighted wedges or sectors, or callouts and annotations of extrema.
- Expected, not a defect: one dominant wedge, a sliver near the center, an empty sector where the value is zero, a lopsided outline, large wedges that look more dominant than their values, a small gap where separators meet in the center, faint spokes, and a plain value label at every wedge in addition to the ring labels.
