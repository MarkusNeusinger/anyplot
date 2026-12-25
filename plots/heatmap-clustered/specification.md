# heatmap-clustered: Clustered Heatmap

## Description

A heatmap with hierarchical clustering dendrograms on both rows and columns, showing both data values and their hierarchical relationships. Rows and columns are automatically reordered based on clustering results to reveal natural groupings in the data. Essential for discovering patterns in high-dimensional data where similar observations or variables should be visually grouped together.

## Applications

- Gene expression analysis identifying co-expressed genes and sample clusters
- Customer segmentation revealing behavioral patterns and market segments
- Feature correlation analysis with automatic grouping of related variables
- Comparison of places, products or survey respondents by many measures at once

## Data

- `y` (string) - the row label of the cell (e.g., an item being compared); one row per cell, and each `y`, `x` pair occurs once
- `x` (string) - the column label of the cell (e.g., a measure or a sample)
- `value` (numeric) - the cell's value for color mapping, as measured or already standardized; rows and columns are clustered on the values the colors show
- `row_group` (categorical, optional) - a known group of the row label (e.g., the category of an item), the same in every cell of that row; drawn as a color strip beside the rows
- Size: 10-40 row labels, 8-30 column labels; on a larger table the names no longer fit beside the cells and may be left out on that side

## Notes

- Cluster both rows and columns, reorder both by the result and draw a dendrogram on each (clustermap style); only a side with an order of its own, such as months or dose steps, may keep that order instead, and then it has no dendrogram
- Use a diverging colormap centered on zero for data that spreads to both sides of zero, and a sequential one for data without such a middle, such as counts or shares
- On a diverging colormap, the high end takes the color the field expects there, such as red for warm or for high gene expression; where the field expects none, either end can be the high one
- Include a color bar with a title that names the quantity, and its unit where it has one; where the values are standardized, the title or the subtitle says so and, as far as it is known, over what, for example, z-score per row, z-score per measure or z-score against a control group
- Where the rows or the columns are measures in different units, both the colors and the clustering use values brought to one scale per measure, for example, z-scores, so that no unit dominates by the size of its numbers; values that share one unit can stay as they are
- Draw a group color strip beside the rows only when the optional `row_group` column is present
- Ward's method with Euclidean distance is a common choice for the clustering; average or complete linkage serves as well
- A missing value, or a row and column pair without a cell, stays recognizable as missing, for example, a gray or hatched cell with an entry in the legend, and never takes the color of a zero; the clustering leaves missing cells out of its distances or imputes them for the ordering only

## What a good version looks like

- A good version shows: a dendrogram along the rows and another along the columns, as the Notes ask, each leaf lined up with its row or column of cells; a side that keeps an order of its own, as the Notes allow, has none.
- A good version shows: rows and columns reordered by the clustering, except a side that keeps an order of its own as the Notes allow, so similar rows and columns sit next to each other and blocks of like values emerge, with every name that is shown at its own row or column.
- A good version shows: a color bar whose title fits the values: under z-score per row, for example, each row that varies averages zero with a spread of about one, so no block of rows is much paler than the rest; for data on both sides of zero, a diverging colormap with zero in the middle, equally strong on both sides.
- A good version shows: dendrograms drawn to scale, each joint at a height proportional to the distance of its merge and each bracket ending at the two branches or leaves it joins, in thin lines visible in both themes and taking a smaller share of the figure than the matrix.
- A good version shows: a group color strip beside the rows where the data gives the optional row_group, as the Notes ask, aligned cell by cell with the rows it annotates and explained by a legend.
- Expected, not a defect: a row and column order that looks arbitrary by label, blocks of unequal size, rows that fit no cluster, low merges crowded near the leaves, dendrograms without a height axis, and no in-cell numbers on a large matrix.
