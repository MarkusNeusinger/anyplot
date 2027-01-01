# treemap-voronoi: Voronoi Treemap with Area-Proportional Cells

## Description

A Voronoi treemap divides a circle into convex polygon cells whose areas are proportional to their values. The data has two levels: groups form larger regions of the circle, and each region is divided again into the cells of its items. Compared with a rectangular treemap, the organic polygon cells avoid long thin slivers and make the part-to-whole structure easy to read at both levels. Statisticians and data journalists use it for consumer price baskets and public budgets, and proteomics researchers use it for the protein content of a cell.

## Applications

- Household spending per month by area of life (Housing, Food, Transport, Leisure) and item (Rent, Groceries, Fuel)
- A public budget broken down by department and program
- Protein mass in a cell by functional category and individual protein

## Data

- `group` (string) - the larger region an item belongs to, for example Housing
- `item` (string) - one cell, for example Rent
- `value` (numeric, greater than zero) - amount that sets the cell area, for example 920 (EUR per month)
- Size: 5 to 8 groups with 2 to 6 items each, 20 to 40 items in total
- Example: a monthly household budget in EUR with groups such as Housing, Food, Transport, Health, Leisure and Savings; shares in percent are computed from `value`, not stored as a column

## Notes

- The layout is an iterative weighted Voronoi diagram (power diagram): seed positions and weights are adjusted step by step, in the manner of Lloyd's relaxation, until each cell's area matches its target share; a plain Voronoi diagram of the seeds does not do this
- The hierarchy is built top-down: the group regions are computed inside the circle first, then the items inside each group region, with a fixed random seed so the layout is reproducible
- At each level, the absolute area errors of the cells add up to about 1 percent of the divided area or less
- Cells are convex polygons that fill the bounding circle without gaps or overlaps; the circle may be a polygon with many sides, as long as it reads as a circle, neither oval nor with visible corners
- Each cell can be computed by cutting its region with one straight line (half-plane) per other seed, so no dedicated Voronoi-treemap package is needed
- Group borders are thicker than item borders, and the items of one group share a color family: paler and darker versions of one color, which is also the group's color in the legend where there is one; each group is named in a legend or by a label at its region
- Large cells, which means every cell of about 3 percent or more whose name fits, carry the item name and its share in percent; small cells can stay unlabeled, but a cell whose name fits, wrapped if need be, is not left bare while a clearly smaller one has a label
- A title, subtitle or legend title says what quantity the areas show, clearly enough to tell an amount from a count, for example `Monthly spending (EUR)`
- Where a version has hover text, it names the cell under the pointer with its group, value and share; where a legend click hides cells, it hides the whole group together with its labels
- Position has no meaning, so there are no axes or gridlines
- Differs from `treemap-basic`, which uses nested rectangles, and from `voronoi-basic`, where given seed points define the cells and area encodes nothing
- Reference: Voronoi treemaps as hierarchical, space-filling weighted Voronoi diagrams, https://arxiv.org/html/2508.03445v2 (section 1)

## What a good version looks like

- A good version shows: a circle completely filled with convex polygon cells, each with an area proportional to its value, with no gaps, overlaps or cells spilling outside the circle.
- A good version shows: each group's items sitting together in one contiguous region, outlined by a border visibly thicker than the borders between items, as the Notes ask.
- A good version shows: one color family per group, with its items in distinct shades of that hue, and every group named in a legend or at its region, so groups are told apart and identified in both themes.
- A good version shows: the item name and its percentage share inside the larger cells, readable against the fill in both themes; small cells may stay unlabeled. The title, subtitle or legend title says what quantity the areas show.
- Expected, not a defect: irregular polygon shapes, cells of very different size and an arrangement that carries no meaning; position comes from the layout, not from the data.
- A good version shows: where cells are irregular, compact polygons of roughly equal width and height rather than long splinters, and no axes, ticks or gridlines anywhere.
