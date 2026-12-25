# radar-basic: Basic Radar Chart

## Description

A radar chart, also called a spider or web chart or a star plot, shows the profile of one or a few things across several attributes measured on the same scale. Each attribute has its own spoke from a common center, and straight lines join the values into a closed polygon whose shape shows at a glance where a profile is high, low or uneven. That shape changes with the order of the spokes, and its area is no total score; exact values and close comparisons are easier to read in a bar chart or a dot plot. Values by compass direction or by step of a cycle, such as months, read better in a polar or rose chart.

## Applications

- Comparing the sensory profile of two foods or drinks, with the mean intensity a tasting panel gave each attribute
- Comparing products or places on several criteria that one survey or test rated on the same scale
- Showing how the condition of a site, a building or a process changed between two inspections that scored the same criteria
- Showing where a single service, device or building is strong and where it is weak across the criteria of one assessment

## Data

- `category` (string) - the attribute each spoke stands for, one row per spoke
- `value1, value2, ...` (numeric) - the value of each series for that attribute, one column per series, all on the same scale (for example 0 to 10, 1 to 5 or 0 to 100)
- `series` (categorical) - optional, the name of the series where the data are in long format
- Size: 5-8 axes and 1-3 series, best one or two; more series belong in `radar-multi`
- Example: one to three invented products, places or processes, rather than persons, with the mean ratings or scores that one survey, test, inspection or tasting panel gave them on the same scale; high and low values that use much of it, related attributes side by side, and names whose high end is clear, such as low price instead of price

## Notes

- All axes share one scale, and the title, a subtitle or a scale title says, as far as the table tells it, what kind of number the values are and on which scale, for example mean intensity from 0 to 10; where the table mixes units, the same text says how they were brought to one scale
- The center is the lowest value the scale allows, such as 0 on a scale from 0 to 10 or 1 on a scale from 1 to 5; rings stand at regular steps, and each ring, the outermost included, has its value on it or right beside it, clearly nearer to it than to the next ring
- Each axis is named outside the outermost ring, and no outline makes a ring value hard to read; several series have distinct colors and a legend or a name at each polygon
- The outline of each series stands out from rings, spokes and fills and can be followed all the way around, also through the fill of another series; a light fill is optional, and with three series outlines alone are often clearer. The area is no measure: twice as far out covers four times the area
- The spokes typically start at the top and run clockwise in the order of the table

## What a good version looks like

- A good version shows: one spoke per attribute, evenly spaced around one center, with the same value equally far out on every spoke, so that the rings look round or like regular polygons, not stretched. Each attribute is named outside the outermost ring, where no line or other text makes it hard to read.
- A good version shows: each series as a polygon with straight sides whose corners lie on the spokes at their values, closed from the last spoke back to the first and never smoothed. Its outline stands out from rings and spokes and can be followed all the way around; any dots at its corners leave it readable as one line.
- A good version shows: rings at regular steps from a center at the lowest value of the scale, lighter than the data, visible in both themes, with values at the rings that no outline makes hard to read. The title, a subtitle or a scale title names the kind of number, such as mean rating or score; a range alone does not.
- A good version shows: where several series are compared, a distinct color for each and a legend or a name at each polygon. Fills are optional; where they are drawn, they are light enough that every outline can be followed and the rings and their values can be made out through them.
- A good version shows: the basic variant's one to three polygons on one set of spokes, with no added reference, target or mean line, ring or polygon, highlighted spoke, sector or band, callout on gaps or extremes, or second panel. An average or a target that is a column of the data is a series like any other.
- Expected, not a defect: polygons that overlap or nearly coincide on some axes, irregular and spiky outlines, unfilled polygons, round rings behind straight-sided polygons, a value near the center, value labels at the corners of a single series, and a shape and area that depend on the order of the axes.
