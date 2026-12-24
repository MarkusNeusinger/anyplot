# facet-grid: Faceted Grid Plot

## Description

A grid of subplots where each cell shows the same type of plot for a different subset of data, split by one or two categorical variables. Enables systematic comparison across multiple dimensions.

## Applications

- Multi-dimensional data exploration
- Comparing patterns across categories
- Conditional distribution analysis
- Publication-ready multi-panel figures

## Data

- `x` (numeric) - First axis variable for the base plot
- `y` (numeric) - Second axis variable for the base plot
- `row_facet` (categorical) - Variable to split rows
- `col_facet` (categorical) - Variable to split columns
- Size: up to about 12 panels, each with enough observations to show its own pattern: some dozens of points for a scatter plot, more for a histogram, fewer for a line measured at fixed steps
- Example: one numeric relationship recorded for two categorical variables of two to four levels each; its level, slope or spread changes visibly from row to row or from column to column, while the value ranges of the groups still overlap on the shared axes

## Notes

- All subplots share the same axes scales by default
- Can facet by row, column, or both
- Base plot can be scatter, line, histogram, etc.
- Labels identify each facet's category
- A fitted line or curve is optional. Where one is drawn, it is the fit of that panel's own points, follows the shape of the cloud, and ends about where that panel's data end instead of running on across empty range

## What a good version looks like

- A good version shows: the same kind of base plot in every panel, each panel holding only the data of its own facet category with the marks at their data values, and the panels arranged by row, by column or by both, as the Notes allow.
- A good version shows: the same axis scales in every panel, the default the Notes name, so a position means the same value in each panel and patterns compare directly; where a scale is freed instead, every panel whose scale differs carries its own tick labels.
- A good version shows: a label on every facet that names its category, readable in both themes: column and row headers or one short title per panel naming both when faceting by both, otherwise a strip or title per panel. The labels take only a small share of the canvas, so the room goes to the panels.
- A good version shows: plot areas of equal size aligned in rows and columns, so that panels sharing a scale can be compared along a row and down a column; gridlines, if drawn, faint but visible in both themes and at the same values in those panels; gaps that keep the texts of neighboring panels apart.
- A good version shows: one color for the data marks of all panels, or color mapped the same way in every panel. A color for a further variable is explained once for the whole figure; a color that only repeats a row or column category is already explained by the headers, so no legend takes room from the panels.
- Expected, not a defect: panels with very different numbers of points, a sparse or empty panel for a combination the data lacks, unused room in a panel whose subset covers only part of the shared range, and tick labels and axis titles drawn only on the outer panels when scales are shared.
