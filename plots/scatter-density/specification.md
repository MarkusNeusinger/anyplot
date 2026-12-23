# scatter-density: Scatter Plot Colored by Point Density

## Description

A scatter plot in which every observation stays a point and its color shows how many other points lie close to it. The density is computed from the x and y positions themselves, so dense regions of a large sample stand out while single outliers stay visible as individual points. It is the tool of choice where a plain scatter plot of thousands of points turns into one solid blob, and it is often used to compare estimated against measured values.

## Applications

- Validating satellite estimates of forest biomass against field measurements in remote sensing
- Finding cell populations in a two-channel flow cytometry measurement
- Comparing the predictions of a machine learning model with the true values of a large test set

## Data

- `x` (numeric) - first variable on the horizontal axis, for example a measured value of 12.4
- `y` (numeric) - second variable on the vertical axis, for example the estimate 11.9 for the same item
- Size: 2,000 to 5,000 rows, one per point, with at least one dense region and a sparse fringe
- Example: synthetic estimated-versus-measured values, mostly close to the 1:1 line with a dense core and a scattered fringe of outliers; the density is calculated from `x` and `y` and is not a column. Two different quantities, such as two fluorescence channels of a cell measurement, suit the chart just as well and need no 1:1 line

## Notes

- The density at each point is a two-dimensional kernel density estimate or the number of neighbors within a fixed radius (as in R's ggpointdensity, where the radius follows the smoothing bandwidth); if the axes have different units, both are scaled before distances are measured
- The smoothing is narrow enough that an isolated point beside the core keeps a color near the sparse end of the ramp; that color counts, not the bandwidth rule. A bandwidth taken from the overall spread is often too wide where the points run along a line or form separate clusters: a clearly smaller bandwidth or radius helps in both cases, a kernel that follows the covariance of the points only along a line
- Points are drawn in order from low to high density, so sparse points never cover dense ones
- No point is dropped, moved, jittered or merged into a bin; a zoom that is needed limits the view only, never the data the density is computed from
- Use small, opaque markers suited to thousands of points
- The colormap is the sequential Imprint ramp for marks, its sparse end stays visible against the background, and a color bar names the density measure (for example "Point density (KDE, share of peak)" or "Neighbors within radius"); its numbers are preferably a share of the peak or a count, which read without knowing a density's unit
- If both axes hold the same quantity, they share one scale with equal aspect and a labeled 1:1 line is drawn
- Differs from `scatter-color-mapped`, which colors points by a third column of the data; here the color comes from the positions themselves. `histogram-2d` and `hexbin-basic` replace the points with bins, `contour-density` draws contour lines with the points as an optional overlay, and `heatmap-geographic` lays a continuous density layer over a map
- Reference: https://cran.r-project.org/web/packages/ggpointdensity/readme/README.html

## What a good version looks like

- A good version shows: every observation as its own small point at its exact (x, y) value, none dropped, moved or binned, as the Notes ask.
- A good version shows: point color computed from the positions on one sequential colormap, with a color bar that names the density measure, and isolated points beside the core colored near the sparse end.
- A good version shows: the densest points drawn on top, so the core of the sample reads as a bright or dark concentration and is not hidden under sparse points.
- A good version shows: the sparsest points, at the low end of the colormap, still clearly visible against the background in both themes.
- A good version shows: where both axes hold the same quantity, one shared scale with equal aspect and a labeled 1:1 line, as the Notes ask.
- Expected, not a defect: a solid-looking core where points overlap completely, isolated outliers far from the core, and a color bar whose upper range is used by only a few points.
