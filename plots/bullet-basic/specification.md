# bullet-basic: Basic Bullet Chart

## Description

A bullet chart displays a single measure against qualitative ranges and a target marker, designed by Stephen Few as a space-efficient alternative to gauge charts. The linear format shows actual performance as a bar, a target as a vertical marker, and background bands representing qualitative ranges (poor/satisfactory/good). Its compact design allows multiple bullet charts to fit on a single dashboard for easy comparison across metrics.

## Applications

- Displaying sales performance against quarterly quotas in executive dashboards
- Showing project completion percentage against milestone targets in PMO reports
- Comparing actual vs budgeted expenses across departments in financial reviews
- Visualizing quality metrics (defect rates, SLA compliance) against acceptable thresholds

## Data

- `actual` (numeric) - The current/measured value to display as the primary bar; one row per bullet
- `target` (numeric) - The goal or target value shown as a vertical marker line
- `range_1` through `range_n` (numeric) - the upper thresholds of the qualitative bands, ascending, one column per band (e.g., 50, 75 and 100 for poor, satisfactory and good)
- `label` (string, optional) - Category or metric name for the bullet chart
- Size: Single value display per bullet; multiple bullets can be stacked vertically
- Example: actual = 75, target = 90, range_1 to range_3 = 50, 75, 100 for a KPI at 75% with 90% target

## Notes

- Use grayscale shading for background bands to keep focus on the primary measure bar
- The target marker should be a thin contrasting line (often black) perpendicular to the bar
- Horizontal orientation is most common; vertical can be used when space requires it
- Consider adding the actual value as a text label for precise reading
- Several bullets share one scale when they compare related metrics or are percentages themselves. Metrics in different units each get an own axis from zero, or are converted to a shared percentage scale whose title says what 100 % is

## What a good version looks like

- A good version shows: a measure bar, narrower than the bands behind it, extending from zero to the actual value on a linear scale, so its length stays proportional to the value.
- A good version shows: the target as a thin marker line perpendicular to the measure bar at the target value, contrasting with both the bar and the bands in both themes.
- A good version shows: the qualitative bands as grayscale shades in a steady light-to-dark progression behind the bar, each ending at its threshold and distinguishable from its neighbors and from the page in both themes.
- A good version shows: several bullets, if drawn, stacked with their labels beside them and aligned on one common scale where they compare related metrics. Where other units were converted to a shared percentage scale, its title says percent of what, and calls it the goal only where every target marker sits at the hundred mark.
- A good version shows: the basic variant's three layers per bullet (bands, measure bar and target marker), with the actual-value label the Notes allow, one measure-bar color throughout, and no reference lines besides the target marker, highlights, color change by performance, callouts, trend line or extra series.
- Expected, not a defect: the target marker drawn across the measure bar, a measure that falls short of or passes the target, and bands with no color bar or legend entry, since their shading marks qualitative ranges, not a measured value.
