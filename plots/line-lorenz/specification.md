# line-lorenz: Lorenz Curve with Gini Coefficient

## Description

A Lorenz curve plots the cumulative share of income or wealth against the cumulative share of the population, ordered from poorest to richest, with the diagonal of perfect equality as reference. The further the curve sags below the diagonal, the more unequal the distribution, and the Gini coefficient condenses that gap into one number between 0 (perfect equality) and 1 (one person holds everything). Economists, social policy analysts, journalists and ecologists use it to compare inequality across countries, years or populations.

## Applications

- Comparing the income distribution of several countries or years
- Showing how a tax or a transfer changes inequality, with the curve before and after it
- Describing how unequal the sizes of plants in a population are

## Data

- `group` (string) - the population a curve belongs to, for example Veldania (an invented country)
- `population_share` (numeric, 0 to 1) - cumulative share of the population, poorest first, for example 0.40
- `income_share` (numeric, 0 to 1) - cumulative share of the income they receive, for example 0.18
- Size: 2 or 3 groups with 20 to 100 rows each, every group including the points (0, 0) and (1, 1)
- Example: invented income samples for two or three countries, each sorted from poorest to richest and accumulated into shares
- The Gini coefficient is calculated from the curve and is not a column

## Notes

- As long as no income is negative, each curve runs from (0, 0) to (1, 1), never falls, is convex and never rises above the diagonal; its points are joined by straight segments, because a smoothed line can bend the wrong way between them and no longer fits the Gini coefficient
- Draw the diagonal of perfect equality from (0, 0) to (1, 1) and name it, for example "Line of equality"
- The gap between each curve and the diagonal is shaded, and every curve stays readable where gaps overlap: the area directly above a curve, up to the next curve or the diagonal, reads as a faint tint of that curve's own color in both themes, that is, its color mixed lightly into the page background. Two ways lead there: the largest gap is painted first and each smaller one covers it with a solid tint, or each curve is shaded only up to the next one. The painting order alone does not help, because translucent fills on top of each other mix to a hue that matches the wrong curve or none. Where two curves cross, the smaller gap may keep its tint on both sides of the crossing
- Groups with a natural order, such as years or income before and after a tax, take ordered steps of the sequential Imprint ramp for marks, with slightly stronger tints, because neighboring steps lie close together; unrelated groups take the categorical colors
- Print the Gini coefficient for each curve, in the legend or next to the curve; it equals twice the area of its gap (G = 1 − 2 × area under the curve, computed with the trapezoidal rule), shown from 0 to 1 with two decimals
- Both axes run from 0 to 100 percent on a square plot area, with percent tick labels; a margin of about 1 percent around that range is fine and keeps the lines whole at the edges. The x axis title says how the population is sorted, for example "Cumulative share of households, poorest first"
- Check values: these hold for a curve taken from the distribution's own Lorenz formula, not for a sample of incomes, whose Gini coefficient often differs by 0.03 to 0.09 at this size and occasionally by more than 0.2. Pareto incomes with α = 2 give the curve L(p) = 1 − √(1 − p) and a Gini coefficient of 1/3, printed as 0.33 ([source](https://en.wikipedia.org/wiki/Pareto_distribution)); log-normal incomes whose logarithm has standard deviation 1 give erf(0.5) = 0.52 ([source](https://en.wikipedia.org/wiki/Gini_coefficient))
- Differs from the existing `gain-curve` spec, which ranks cases by model score from the highest down, so its curve normally lies above the diagonal; `line-impurity-comparison` shows Gini impurity, which is a different measure
- Reference: [Our World in Data, What is the Gini coefficient?](https://ourworldindata.org/what-is-the-gini-coefficient), which shades the area between curve and line of equality and labels the diagonal

## What a good version looks like

- A good version shows: cumulative share of income on the y axis against cumulative share of the population on the x axis, both from 0 to 100 percent on a square plot area.
- A good version shows: one curve per group, each starting at the bottom-left corner, ending at the top-right corner, never falling and sagging below the diagonal, drawn through its computed points in straight segments.
- A good version shows: the diagonal of perfect equality from corner to corner, named on the plot or in the legend and told apart from the group curves in both themes.
- A good version shows: the space between the curves and the diagonal shaded and, where curves do not cross, the area directly above each curve in a faint tint of that curve's color, so every curve and its shading stay distinguishable in both themes.
- A good version shows: each group's Gini coefficient with two decimals next to its curve or in the legend, matching how far that curve sags, so the more unequal group has the larger number.
- Expected, not a defect: nested shaded areas where one gap lies inside another, a tint that ends at the next curve or runs on past a crossing, gridlines hidden under a solid tint, curves that cross or meet at both corners, and small kinks at the computed points.
