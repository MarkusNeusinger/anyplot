# box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons

## Description

One box plot per group, with horizontal brackets above the compared pairs of groups, each bracket carrying the corrected p-value or significance stars of the test between those two groups. It is a standard results figure in biology, medicine, psychology and materials science papers, because it shows the distributions and the outcome of the pairwise tests in one picture. Use it when a reader needs both the spread of each group and the answer to "which groups differ?".

## Applications

- Comparing plant height under several fertilizer doses in an agronomy trial
- Comparing a control group with several treatment groups in a medical study
- Comparing the tensile strength of a material after different heat treatments

## Data

- `group` (categorical) - the group of the observation, for example `low dose`
- `value` (numeric) - one measurement, for example 35.9 (plant height in cm)
- Size: 3 or 4 groups with 10 to 30 rows each, one row per observation; the groups are independent samples, so no person or item is measured in two of them
- Example: quartiles, whiskers, outliers and p-values are calculated from these rows in the code; they are not columns

## Notes

- Standard box elements: a box from the first to the third quartile with a median line, whiskers from the edges of the box to the most extreme values within 1.5 times the IQR (no whisker line runs through the inside of the box), and outliers as individual points beyond the whiskers
- Every bracket is a horizontal line with short downward ticks whose ends sit exactly over the centers of the two groups it compares; its label (p-value or stars) sits centered above the line and clear of the end ticks of the bracket on the next level
- Brackets touch neither each other nor the boxes, whiskers and outliers: brackets are stacked on separate levels above the data, and the value axis is extended to leave room for them without squeezing the boxes
- The p-values are computed in the code and corrected for all pairs that were tested, not only the pairs drawn; a caption names the test and the correction method, and says which pairs are drawn when some tested pairs have no bracket. Pooling one standard deviation over all groups is fine unless the spreads differ greatly (the largest more than about twice the smallest); then Welch's t test for each pair is the better choice. Where the language has no t distribution, a short numerical integration of its density is enough
- If stars are used, a note gives their thresholds, for example `*` for P ≤ 0.05, `**` for P ≤ 0.01 and `***` for P ≤ 0.001, and a non-significant pair reads `ns`; if p-values are used, a tiny one reads `P < 0.001`, never 0
- Check values: for the published PlantGrowth table (30 plant weights, three groups `ctrl`, `trt1`, `trt2` of 10, written into the code), t tests with the standard deviation pooled over all three groups and Benjamini-Hochberg correction give 0.194 (ctrl, trt1), 0.132 (ctrl, trt2) and 0.013 (trt1, trt2)
- The PlantGrowth values are ctrl 4.17, 5.58, 5.18, 6.11, 4.50, 4.61, 5.17, 4.53, 5.33, 5.14; trt1 4.81, 4.17, 4.41, 3.59, 5.87, 3.83, 6.03, 4.89, 4.32, 4.69; trt2 6.31, 5.12, 5.54, 5.50, 5.37, 5.29, 4.92, 6.15, 5.80, 5.26
- Differs from `cat-box-strip`, which overlays raw points but tests no pairs, and from `box-notched`, where notches hint at different medians but no pair carries a test result

## What a good version looks like

- A good version shows: one box per group with median, quartile box, 1.5 IQR whiskers and outlier points, on a value axis that is not forced to zero.
- A good version shows: every bracket ending exactly over the centers of the two groups it compares, with short downward ticks at both ends and its label centered above the line.
- A good version shows: brackets on separate stacked levels that touch neither each other nor any box, whisker or outlier, with the boxes still filling most of the plot height.
- A good version shows: a caption naming the test and the correction, plus the star thresholds and an ns label on any non-significant pair where stars are used, or the Notes' less-than form instead of zero for a tiny p-value where numbers are used.
- Expected, not a defect: several bracket levels in the upper part of the plot, brackets that span over a group in between, and pairs labelled ns.
- A good version shows: where a bracket spans over an intermediate group, it rises above that group's whisker and outliers too, so the line stays clear of every mark below it.
