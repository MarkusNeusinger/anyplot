# bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes

## Description

A combo chart shows one measure as columns and a second measure, in a different unit, as a line over the same ordered periods. The columns read against a left y axis that starts at zero, and the line reads against its own right y axis. Business reporting, finance and operations teams use it to read an amount and a rate together, for example whether the gross margin holds while revenue grows.

## Applications

- Finance: monthly revenue in thousand EUR as columns with the gross margin in percent as a line
- Logistics: orders shipped per week as columns with the share delivered on time in percent as a line
- Customer support: tickets per month as columns with the average first-response time in hours as a line

## Data

- `period` (date or ordered string) - the period of one column and one line point, for example 2025-01
- `bar_value` (numeric, zero or more) - the column height, for example 420 (revenue in thousand EUR)
- `line_value` (numeric) - the height of the line point, for example 18.5 (gross margin in percent)
- Size: 6 to 24 periods, one row per period
- Example: 12 months of revenue in thousand EUR with the gross margin in percent; the measure names and units are constant text for the axis titles, not columns. In some periods the two measures move together and in others apart, so the line neither repeats nor mirrors the column tops

## Notes

- The column axis is on the left and starts at zero; the line axis is on the right and has its own range, which its tick labels show
- Each axis title names its measure and unit, and each axis is tied to its mark by color or by a direct label; a colored axis title or axis line is enough, tick labels may stay in the theme's text color, and a legend is then optional
- Each line marker sits at the horizontal center of its column
- Gridlines, if drawn, belong to one of the two axes only and end at the right axis, so none runs through its tick labels
- The two scales are independent, so a point where the line meets a column top has no meaning, and the ranges are not tuned to suggest one
- Periods keep their natural order and are never sorted by value
- Differs from `bar-pareto`, which sorts one measure in descending order and draws the cumulative percentage of those same bars as its line; here the line is a separate measure
- Differs from `climograph-walter-lieth`, where the two scales are locked at a fixed ratio; here they are free
- Reference: the Power BI "Line and clustered column" combo chart with a secondary y axis (https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-combo-chart)

## What a good version looks like

- A good version shows: one column per period rising from a zero baseline on the left axis, with periods in their natural order along the shared x axis.
- A good version shows: one line marker per period centered over its column, joined into a line that reads against its own right axis.
- A good version shows: an axis title on each side naming its measure and unit, with each axis tied to its mark by a matching color or a direct label.
- A good version shows: gridlines from one axis only, or none, so no second set of lines competes with the first.
- Expected, not a defect: the line crossing column tops or running above or below all columns, since the two scales are independent.
- A good version shows: where the line crosses column tops, the line axis range follows its own data rather than a range tuned to make the two marks meet.
