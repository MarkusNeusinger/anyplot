# alluvial-basic: Basic Alluvial Diagram

## Description

An alluvial diagram visualizes how entities flow or transition between discrete categories across multiple time points or ordered stages. Where a Sankey diagram follows a quantity from its sources to its uses, an alluvial diagram shows the same group again in every column, divided into categories that often recur from one time point to the next. Bands connect related segments to show how proportions shift over time, making it ideal for tracking structural changes, migrations, and transitions in categorical data.

## Applications

- Tracking voter migration between political parties across multiple election cycles
- Visualizing customer journey stages from acquisition through retention or churn
- Showing how students transition between academic tracks or performance categories over semesters

## Data

- `time_point` (categorical/ordinal) - discrete time steps or ordered stages (columns)
- `category` (categorical) - the category or state at each time point
- `value` (numeric) - count or proportion of entities in each category at each time point
- `flow` (numeric) - magnitude of transition between categories across time points
- Size: 3-6 time points, 3-8 categories per time point
- Example: An invented group of fixed size counted at four time points and split each time among the same four named categories, with the number that stay in their category and the number that move to each of the others from one time point to the next

## Notes

- Time points should be arranged left-to-right in chronological or logical order
- Use consistent colors for categories that persist across time points
- Band width should be proportional to flow magnitude
- Consider using transparency for overlapping flows to improve readability
- Labels should clearly identify both time points (above or below the columns) and categories (node labels at every column)
- The example data is invented: no real political party, politician, election, company or brand appears in it, and an invented election carries no past year

## What a good version looks like

- A good version shows: one column per time point, in chronological or logical order from left to right, as the Notes ask, each a stack of category blocks whose heights are the categories' values; where bands meet a block they fill that side of it, or the picture says what joined, dropped out or is not drawn.
- A good version shows: bands between neighboring columns only, each with a width proportional to its flow, as the Notes ask, attached to the blocks it leaves and enters; bands that leave or enter the same block do not cross each other; the blocks' vertical order is a layout choice: only heights and widths carry values.
- A good version shows: each category in the same color at every time point, as the Notes ask, with bands tied by color to a category they connect; the transparency the Notes suggest, if used, keeps overlapping bands distinguishable in both themes.
- A good version shows: every time point named above or below its column and the categories named by labels at their blocks in every column, with or without the block's value, as the Notes ask; what the heights count, and the unit of any printed value, is clear from the labels, an axis, a title or a note.
- A good version shows: the basic variant's single alluvial diagram: besides the blocks, the bands, their labels, a legend if drawn and what the bullets above ask for, no highlighted bands or blocks, emphasis that separates stable from changed flows, reference lines, callouts or trend annotations, or second panel.
- Expected, not a defect: bands that cross unless they leave or enter the same block, blended color where translucent bands overlap, hair-thin bands for rare transitions, steep bands that look narrower in the middle because width is measured vertically, and blocks of unequal height that grow or shrink between columns.
