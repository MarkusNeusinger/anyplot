# box-grouped: Grouped Box Plot

## Description

A grouped box plot displays multiple box plots side-by-side within each category, enabling comparison of distributions across subgroups. Each group contains boxes representing different subcategories or conditions, making it ideal for comparisons across two factors, such as the variants of an A/B test in several user segments.

## Applications

- Comparing treatment effects across different patient demographics in clinical trials
- Comparing the time on site between the variants of an A/B test across user segments
- Analyzing performance distributions by department and experience level
- Comparing experimental results across multiple factors in research studies

## Data

- `category` (string) - main group labels (x-axis categories)
- `subcategory` (string) - subgroup identifiers for side-by-side boxes
- `value` (numeric) - numerical values to plot
- Size: 20-200 points per box, 2-6 categories, 2-4 subcategories

## Notes

- Display boxes side-by-side within each category with distinct colors
- Include a clear legend identifying each subcategory
- Maintain consistent box widths across all groups
- Show median line, quartile box, whiskers that end at the last data value within 1.5*IQR of the box, not at that limit itself, and every value beyond them as an outlier point

## What a good version looks like

- A good version shows: within each category, one box per subcategory placed side by side, as the Notes ask, with the categories visibly set apart so each cluster of boxes reads as one group.
- A good version shows: each subcategory in its own distinct color, the same in every category, and a legend naming each subcategory, as the Notes ask.
- A good version shows: boxes of one width across all groups, as the Notes ask, on one shared value axis that is not forced to zero.
- A good version shows: each box spanning the first to the third quartile with a median line visible against the fill in both themes, whiskers reaching to the most extreme values within 1.5 times the IQR of the box, and values beyond them as individual points at their values, as the Notes ask, easy to see in both themes.
- Expected, not a defect: outlier points beyond the whiskers, boxes of very different length and position inside one category, whiskers of unequal length, and neighboring boxes whose value ranges overlap; they are the comparison the chart exists to show.
