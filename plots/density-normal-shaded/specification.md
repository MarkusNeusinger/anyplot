# density-normal-shaded: Normal Distribution Curve with Shaded Probability Region

## Description

The theoretical bell curve of a normal distribution, drawn from its density formula, with one tail, both tails or a central interval shaded and the shaded probability written on the plot. It shows a probability as an area under the curve, so statistics teachers, students and quality engineers use it to explain hypothesis tests, critical values and the 68-95-99.7 rule. Unlike a kernel density plot of observations, the curve here is exact and the shaded area is the message.

## Applications

- Showing the rejection region of a two-sided hypothesis test at a 5% significance level, with both tails beyond the critical values ±1.96 shaded
- Teaching which share of values lies within one, two or three standard deviations of the mean (the 68-95-99.7 rule)
- Estimating which share of a normally distributed part length exceeds an upper specification limit, for example the share of values above 130 for mean 100 and standard deviation 15

## Data

- `x` (numeric) - evenly spaced position on the value axis, for example 1.96; a cut-off that the spacing misses gets its own row so the fill starts exactly there
- `density` (numeric) - the normal density formula evaluated at `x`, for example 0.0584 at x = 1.96 for mean 0 and standard deviation 1
- Size: 200 to 500 rows spanning four standard deviations below the mean to four above it
- Example: the standard normal distribution (mean 0, standard deviation 1) with cut-offs at ±1.96; the mean, standard deviation and cut-offs are constants, not columns. For a shaded tail, a cut-off within about 2.5 standard deviations of the mean leaves the region visible; at 3.6 the fill is thinner than the curve line

## Notes

- The fill reaches from the curve down to zero and starts exactly at the cut-off, with no gap or overshoot
- Two shaded tails are filled separately, with no fill of the same color in the region between them
- The printed probability is calculated from the distribution's cumulative distribution function and equals the shaded area, including the part of a tail beyond the end of the axis; for two tails, the text says whether it means each tail or both together
- Cut-offs or standard deviation steps are marked on the x axis, and the density axis starts at 0; where x has a unit, the density axis title preferably names the inverse of it, for example "Probability density (per g)"
- A cut-off is printed with enough digits that the printed probability follows from it: for mean 18.6 and standard deviation 0.9, the lower 2.5% end at 16.84, while 16.8 is exactly two standard deviations away and gives 2.3%
- Check values: on the standard normal curve, 0.025 lies in each tail beyond ±1.96 (0.05 in both) and 0.6827 within ±1; for mean 100 and standard deviation 15, 0.0228 lies above 130 ([NIST table](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3671.htm))
- Differs from `density-basic`, which smooths observations into a kernel estimate; `histogram-returns-distribution` and `histogram-capability` draw a histogram of observed data with a fitted normal curve on top
- Reference: [Areas under normal distributions](https://onlinestatbook.com/2/normal_distribution/areas_normal.html), which shades the central 68% and 95% and an upper tail on bell curves with different means and standard deviations

## What a good version looks like

- A good version shows: one smooth, symmetric bell curve centred on the mean, spanning four standard deviations each side, on a density axis that starts at zero.
- A good version shows: the shaded region filled from the curve down to zero, starting exactly at each cut-off, with the unshaded part of the area under the curve clearly distinct from it.
- A good version shows: where both tails are shaded, two separate fills with no fill of the same color in the central region between them.
- A good version shows: the probability printed on the plot near the shaded region, matching the area computed from the distribution, and saying for two tails whether it is per tail or the total.
- A good version shows: the cut-offs or standard deviation steps marked on the x axis with their values readable.
- Expected, not a defect: a curve that sits almost on the zero line at both ends of the axis, and thin tail slivers that are hard to see next to a much larger unshaded area.
