# hexbin-basic: Basic Hexbin Plot

## Description

A hexagonal binning plot that visualizes the density of 2D point data by aggregating points into hexagonal bins. The color intensity of each hexagon represents the count of points within it, making it ideal for revealing density patterns in large datasets where traditional scatter plots would show overlapping points. Hexagonal bins provide better visual representation than square pixels due to their isotropy (equal distance to neighboring cells in all directions).

## Applications

- Visualizing millions of GPS coordinates to identify traffic hotspots or popular locations in urban analytics
- Analyzing financial tick data to find price-volume density clusters in trading patterns
- Exploring sensor readings from IoT devices to detect concentration patterns in environmental monitoring
- Identifying user interaction hotspots in click-stream or eye-tracking data analysis

## Data

- `x` (numeric) - X-axis coordinate values
- `y` (numeric) - Y-axis coordinate values
- Size: 1,000-1,000,000+ points (designed for large datasets where scatter plots become unreadable)
- Example: Randomly generated bivariate data with clustered distribution

## Notes

- Include a color bar to show the density scale
- Use a sequential colormap, so that sparse and dense hexagons are clearly told apart
- Gridsize parameter controls bin resolution (higher = smaller hexagons, more detail)
- The hexagons look regular on screen, neither flattened nor stretched: a hexagon with a point at the top is about 0.87 times as wide as it is high
- Each point counts for the hexagon it lies in; rounding it to a row first and then to a column counts offset rectangles instead and puts about one point in twelve into a neighboring hexagon. A library's own hexbin function is fine
- Consider log scale for color mapping when density varies widely

## What a good version looks like

- A good version shows: hexagons of one size that look regular on screen, tiling the occupied area edge to edge, each colored by the number of points that fall inside it, so the dense cores and sparse fringes of the cloud read at a glance.
- A good version shows: a sequential colormap, as the Notes ask, in which the sparsest filled hexagons still stand out from the page in both themes, and a color bar labeled as a count or density, or as a log count when the log scale the Notes suggest is applied.
- A good version shows: hexagons sized to the sample: small enough to resolve clusters and gradients, large enough that the filled area reads as a continuous density surface rather than a speckle of single-count cells.
- Expected, not a defect: empty hexagons left blank or in the lowest color around the cloud, a ragged outer outline, and a few isolated low-count hexagons from outlying points.
- A good version shows: the basic variant's hexagons only: besides the color bar the Notes ask for, no individual points drawn on top, no marginal distributions, no contour, trend or reference lines, no highlighted hexagons, and no callouts or count labels.
