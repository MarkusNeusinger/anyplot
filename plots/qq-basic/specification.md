# qq-basic: Basic Q-Q Plot

## Description

A Q-Q (Quantile-Quantile) plot compares the distribution of a dataset against a theoretical distribution (typically normal) or another dataset. Points are plotted by matching sample quantiles to theoretical quantiles, with a reference line indicating perfect distribution match. Deviations from the line reveal distribution characteristics such as skewness, heavy tails, and outliers.

## Applications

- Testing normality assumptions before parametric statistical tests (t-tests, ANOVA, regression)
- Identifying distribution characteristics such as skewness and kurtosis in research datasets
- Quality control analysis to verify process measurements follow expected distributions
- Detecting outliers and data quality issues in experimental data

## Data

- `sample` (numeric) - The observed data values to compare against the reference distribution
- Reference: Normal distribution (default) with parameters estimated from sample
- Size: 30-500 observations recommended for meaningful visual comparison

## Notes

- Points falling along the reference line indicate data follows the reference distribution
- Systematic deviations reveal specific distribution characteristics: a bow to one side of the line indicates skewness, an S-shape across the line indicates heavy or light tails
- Draw a clearly visible reference line: y = x when theoretical quantiles use the sample's estimated parameters (or both axes are standardized), or a line fitted through the quartiles or by least squares when the theoretical axis is in standard-normal units
- Optional: a pointwise confidence envelope around the reference line, drawn fainter than the points
- Axis labels should indicate "Theoretical Quantiles" and "Sample Quantiles"

## What a good version looks like

- A good version shows: one point per observation, its sample quantile paired with the matching theoretical quantile of the reference distribution, every point at its computed quantiles and never jittered or smoothed.
- A good version shows: the reference line the Notes ask for, y = x when the theoretical quantiles carry the sample's parameters or a line fitted through the quartiles or by least squares on a standard-normal axis, clearly visible, running along the whole point pattern and distinct from the points in both themes.
- A good version shows: axis labels that indicate theoretical quantiles on one axis and sample quantiles on the other, as the Notes ask, with both tails of the point pattern inside the plot area.
- A good version shows: the basic variant's one sample against one reference distribution: besides the reference line the Notes ask for and the faint envelope they allow, no second sample or group, further reference lines, highlighted points or regions, callouts or statistic annotations, or marginal histograms.
- Expected, not a defect: points leaving the line in the tails, a bowed pattern for skewed data, an S-shaped one for heavy or light tails, a few outliers at either end and small wiggles around the line; these departures are what the plot is for.
