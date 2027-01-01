# heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data

## Description

A heatmap wrapped around a circle where the angular axis represents a cyclic variable (e.g., hour of day, month) and the radial axis represents a second categorical or ordinal variable (e.g., day of week, year). Cell color encodes the measured value. This visualization reveals patterns in data with inherent cyclical structure that rectangular heatmaps distort, since the first and last angular bins are visually adjacent rather than separated at opposite ends of a row.

## Applications

- Showing website traffic intensity by hour of day (angular) and day of week (radial)
- Visualizing bike rentals by time of day and zone of an invented city
- Displaying energy consumption patterns by month (angular) and year (radial)
- Analyzing sensor data with daily or weekly cycles across multiple stations or categories

## Data

- `angular` (categorical/ordinal) - Cyclic dimension mapped to angular position (e.g., hours 0–23, months Jan–Dec)
- `radial` (categorical/ordinal) - Second dimension mapped to concentric rings outward from center (e.g., Mon–Sun, years)
- `value` (float) - Measured quantity encoded as cell color
- Size: 7–52 radial bins × 12–24 angular bins typical
- Example: Hourly website visits for each day of the week (7 radial × 24 angular = 168 cells)

## Notes

- Angular axis wraps continuously — 0° and 360° are adjacent, preserving cyclic continuity
- Radial axis extends outward from center; innermost ring is the first radial category
- Use a sequential colormap for single-sign data or a diverging colormap when data has a meaningful midpoint
- Label angular positions at readable intervals (e.g., 12am, 6am, 12pm, 6pm for hourly data)
- Label the rings, every one or, when there are many, at a regular interval, each label halfway between the inner and outer edge of its own ring and ideally where it leaves the cell colors readable
- Include a colorbar legend for value interpretation
- Consider adding thin gridlines or borders between cells for readability
- Outer rings have larger area than inner rings; interpret color (not area) as the encoded channel

## What a good version looks like

- A good version shows: each cell as a ring segment at its angular and radial category, the rings concentric with the first radial category innermost, as the Notes ask, and the rings identifiable by labels, each on the ring it names or, outside the circle, level with that ring where it crosses the top spoke.
- A good version shows: the angular axis closing on itself, the last angular bin directly next to the first with no gap or seam between them, as the Notes ask, and angular labels at readable intervals in cyclic order.
- A good version shows: a sequential colormap for single-sign data, or a diverging one centered on the midpoint when the data has a meaningful midpoint, as the Notes ask, with the color bar the Notes ask for.
- A good version shows: the segments of each ring in equal angular widths, tiling the ring; thin gridlines or borders between cells, if drawn, stay subordinate to the cell colors.
- Expected, not a defect: outer-ring cells much larger than inner ones and narrow cells in the innermost rings, both inherent to the polar layout; color, not area, carries the value.
