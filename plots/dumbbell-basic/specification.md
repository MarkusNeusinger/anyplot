# dumbbell-basic: Basic Dumbbell Chart

## Description

A dumbbell chart (also called a connected dot plot or gap chart) compares two values for each category with two dots joined by a line. It extends the Cleveland dot plot, which shows labeled values as dots on a common scale instead of bars. The line shows the size of the gap and the two colors show which value is which, so a change can be read with its direction. It suits before and after, two groups, or the low and high end of a range.

## Applications

- Before and after a change (e.g., the energy use of houses before and after insulation)
- The gap between two groups or places (e.g., the prices of the same groceries in two towns)
- One measure at two moments (e.g., bird counts at the same lakes ten years apart)
- The low and high end of a range per category (e.g., the mean temperature in the coldest and the warmest month of several towns)

## Data

- `category` (string) - One label per row: the thing whose two values are compared
- `start_value` (numeric) - First of the two values: the earlier moment, the first group or the lower end of a range
- `end_value` (numeric) - Second value in the same unit: the later moment, the second group or the upper end of a range; it may be smaller than the first, except in a range
- Size: 5-20 categories for optimal readability
- Example: one measure with its unit for about 10 categories, at two moments, for two groups or as the low and high end of a range; the gaps differ clearly in size, and where the subject allows it some rows hardly differ or run the other way

## Notes

- Horizontal orientation preferred with categories on y-axis and values on x-axis
- Use two distinct colors for the start and end dots and name both, in a legend or with labels at the dots of one row
- Sort by the difference or by one of the two values to reveal patterns; categories with an order of their own, such as years, months or age bands, keep that order
- Connecting line should be thin and subtle to not overpower the dots
- Where the two dots of a row overlap or share one value, neither is moved off its value and the row still shows that there are two, for example with one dot showing as a ring around the other or with a difference label

## What a good version looks like

- A good version shows: two dots per category, one at its start value and one at its end value on a shared value axis, joined by a straight line that spans exactly the gap between them, with no dot moved off its value.
- A good version shows: start dots in one color and end dots in another, as the Notes ask, the same pair in every row, told apart in both themes and named in a legend or by direct labels.
- A good version shows: a connecting line that is thin and subtle, as the Notes ask, so the dots dominate, while it stays visible against the page in both themes.
- A good version shows: rows in the categories' own order where they have one, otherwise sorted by the difference or by one of the two values, as the Notes ask, in the horizontal layout the Notes prefer, with categories on the vertical axis, unless the scenario calls for a vertical one.
- A good version shows: the basic variant's two dots and one line per category, and no third value per row, reference or mean lines, highlighted rows or bands, trend lines, error bars, or callouts beyond plain value or difference labels; if only some rows are labeled, rows with the same difference are treated alike.
- Expected, not a defect: gaps of very different length, a row whose two dots nearly coincide, rows whose change runs against the others, and a value axis that does not start at zero, because dot position, not length from zero, carries the values.
