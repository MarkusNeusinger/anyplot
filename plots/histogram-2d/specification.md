# histogram-2d: 2D Histogram Heatmap

## Description

A two-dimensional histogram that displays the joint distribution of two continuous variables as a heatmap with rectangular bins. Each bin's color intensity represents the frequency or count of data points falling within that region, making it ideal for revealing density patterns, clusters, and correlations in bivariate data. Unlike scatter plots that can become cluttered with large datasets, 2D histograms effectively summarize point density.

## Applications

- Analyzing joint distributions of financial returns across different asset classes
- Visualizing particle collision data density in physics experiments
- Exploring the relationship between customer age and purchase frequency in market research
- Identifying spatial density patterns in geographic coordinate data

## Data

- `x` (numeric) - continuous values for the horizontal axis
- `y` (numeric) - continuous values for the vertical axis
- Size: about 2,000-100,000 points, enough that the bins of the dense core hold dozens of points each and differ by density rather than by chance
- Example: two measured quantities, named with their units, whose joint distribution has a shape a correlation coefficient would not describe, such as a second cluster, a curved ridge or a spread that widens along one axis

## Notes

- Include a colorbar to show the density/count scale
- The colormap is the sequential Imprint ramp for fields: the sparsest occupied bins take the end nearest the page color, the densest the end furthest from it
- The color steps stay visible over the whole range of counts. Where a linear scale would leave most occupied bins in nearly one color, a logarithmic or square-root color scale can spread them; the color bar's ticks still read as plain counts or densities, not as their logarithms or roots
- Empty bins stay blank: the page shows through without a fill or an outline, so that no points and few points look different
- Bins parameter controls resolution (more bins = finer detail but noisier)
- Optional: add marginal 1D histograms on top and right edges for univariate context

## What a good version looks like

- A good version shows: rectangular bins on a regular grid aligned with both axes, neighboring occupied bins meeting without gaps, each colored by the number of points that fall inside it.
- A good version shows: one sequential ramp on which sparse rim, flank and dense core are told apart in both themes, the densest bins standing out most and single-point bins still visible; a color bar titled as a count or density, on which a bin's color is found at its count and a non-linear scale is plain to see.
- A good version shows: numeric axes with round tick values at their true positions rather than bin centers used as labels, and a color bar with a few round count ticks, so that a bin's position and its count can be read off.
- A good version shows: a bin count that fits the sample: fine enough to show the shape of the joint distribution, coarse enough that each dense region reads as a gradient rather than salt-and-pepper noise.
- A good version shows: marginal histograms, if drawn as the Notes allow, on the top and right edges, each sharing its axis with the heatmap so its bars sit over the bins they summarize.
- Expected, not a defect: blank bins at the fringes and a few blank holes near the rim, uneven counts between neighboring bins in the tails, and a few isolated low-count bins from outlying points.
