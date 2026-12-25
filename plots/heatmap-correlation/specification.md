# heatmap-correlation: Correlation Matrix Heatmap

## Description

A heatmap specifically designed to display correlation coefficients between variables, using a diverging color scheme centered at zero. The symmetric matrix visualization makes it easy to identify positive correlations, negative correlations, and independent variables at a glance. Essential for exploratory data analysis, feature engineering, and multicollinearity detection in statistical and machine learning workflows.

## Applications

- Feature correlation analysis in machine learning to identify redundant predictors
- Understanding variable relationships in exploratory data analysis
- Multicollinearity detection before regression modeling
- Portfolio diversification analysis in finance

## Data

- `variable_1` through `variable_n` (numeric) - the variables to correlate, one column per variable and one row per observation; each column's name labels its row and column of the matrix
- Size: 5-15 variables (larger matrices may have readability issues), 50-500 observations

## Notes

- Compute the pairwise Pearson correlations of the variable columns from the observations, each between -1 and 1; the data holds the observations, never a finished matrix
- Use a diverging colormap centered at zero
- Annotate cells with correlation values (2 decimal places)
- Display as symmetric matrix with variable names on both axes
- Consider masking upper or lower triangle to reduce redundancy
- Set colorbar range to fixed -1 to 1 for consistent interpretation

## What a good version looks like

- A good version shows: square cells on a symmetric matrix with the same variable names in the same order on both axes; long names are rotated, never truncated.
- Expected, not a defect: a uniform diagonal of perfect correlations that reads as the matrix's visual axis, and a masked redundant upper or lower triangle.
- A good version shows: a diverging colormap centered on zero, with the color bar fixed to the full correlation range and its midpoint visible, so sign and strength read from color alone; the diagonal has the color of 1, a gray that the scale does not use, or no cell at all.
- A good version shows: each cell's correlation value, as the Notes ask, in a color that switches with cell darkness so the numbers stay legible at both ends of the colormap in both themes.
- A good version shows: a mix of strong, weak and near-zero correlations, positive and negative; a matrix where every off-diagonal value looks alike suggests fabricated data.
