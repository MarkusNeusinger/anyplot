# forest-basic: Meta-Analysis Forest Plot

## Description

A forest plot shows the results of several studies of the same question, one row per study: a marker at the estimated effect and a horizontal line over its confidence interval. A diamond at the bottom shows the pooled estimate of all studies and, by its width, the interval around it, and a vertical line marks the value that stands for no effect. The picture shows at a glance how far the studies agree, which of them are precise, and whether the pooled interval reaches the line of no effect.

## Applications

- Summarizing the trials of a treatment in a systematic review
- Combining experiments on one question in ecology, education or psychology
- Checking how far studies from different places or years agree
- Showing the pooled effect together with the evidence behind it

## Data

- `study` (str) - Study name or identifier
- `effect_size` (float) - Point estimate of the effect (e.g., odds ratio, risk ratio, mean difference)
- `ci_lower` (float) - Lower bound of the confidence interval, usually at the 95 % level
- `ci_upper` (float) - Upper bound of the confidence interval
- `weight` (float, optional) - Study weight in the pooled estimate, shown as marker area
- Size: 5-30 studies
- Example: Invented studies of one question, with invented names and one named outcome; small studies have clearly wider intervals than large ones, and the weights follow from the intervals, so the narrowest interval carries the largest weight

## Notes

- Diamond for the pooled estimate in the bottom row, centered on the pooled value with its tips at the bounds of its interval; both follow from the studies' effects and intervals, typically by inverse-variance weights. A pooled or overall row already in the table is this diamond, not one more study
- Only separate studies of one question are pooled; where the rows are something else, such as regression coefficients, different outcomes or subgroups of one study, there is no diamond. The diamond's label may name the pooling model (fixed or random effects)
- Vertical reference line at the null effect through all rows: 1 for ratios, 0 for differences, correlations and ratios given as logarithms
- Ratios, such as odds, risk or hazard ratios, lie on a logarithmic axis whose ticks read as plain ratios, so that 0.5 and 2 are equally far from the null line; with all intervals close to 1, a linear axis looks the same and is fine. Differences and ratios given as logarithms lie on a linear axis
- Marker area follows the study weight when provided, so twice the weight covers about twice the area; only a marker that would be hard to see at its share may be drawn larger
- Studies typically ordered by effect size or chronologically
- Axis title names the effect measure; the outcome, with its unit if it has one, and the confidence level of the intervals stand there or close to the plot, as far as the data tell them

## What a good version looks like

- A good version shows: one row per study, named at its row, with a marker at its effect size and a horizontal line through it from the lower to the upper confidence bound, in a meaningful order, typically by effect size or chronological as the Notes suggest, and no marker moved off its value.
- A good version shows: the pooled estimate as a diamond in its own row at the bottom, below every study and set apart from the study markers, centered on the pooled estimate with its left and right tips at the pooled interval's bounds, in agreement with the effects and intervals of the rows above it.
- A good version shows: a vertical reference line at the null effect, as the Notes ask, running through all study rows and the diamond's row, on an axis titled with the effect measure and, for ratios, logarithmic with plain ratios at its ticks.
- A good version shows: study markers whose area follows the study weight where weights are provided, as the Notes ask, so that twice the weight looks like about twice the area, every marker visible, only those that would be hard to see larger than their share, and the largest kept within its own row.
- A good version shows: the basic variant's single meta-analysis: study rows, pooled diamond and null line. It may also print each row's effect and interval in figures, a label at the null line and words for its two sides. No subgroups, prediction interval, further reference lines, highlights or callouts.
- Expected, not a defect: intervals of very different width, wide intervals on the lightest studies, a heavy study's marker that covers most of its own narrow interval, intervals that cross the null line, studies on both sides of it, and a pooled interval that is narrower than most or reaches across the null line.
