# dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples

## Description

A stacked dot plot shows every observation as one dot above a number line. Equal or similar values are stacked upward from a common baseline, so the stacks take the shape of a histogram while every single case can still be counted. Schools, introductory statistics courses and reports on small samples use it to show the center, the spread, the gaps and the outliers of a distribution.

## Applications

- Teaching the shape, the center and the outliers of a distribution with data from one school class
- Comparing the waiting times of a few dozen patients in two clinics
- Reporting the fill weights of a small batch in quality control
- Showing the counts from a small biology experiment, such as seeds germinated per tray

## Data

- `value` (numeric) - one observation, for example 7.5 hours of sleep
- `group` (string, optional) - the sample an observation belongs to, for example Class A
- Size: 20 to 80 rows per group, 1 to 3 groups
- Example: the hours of sleep of the pupils of two or three school classes, recorded in half hours
- The bins and the height of each stack are calculated and are not columns

## Notes

- One dot is always one observation, so the number of dots equals the number of rows. A short text in the plot says so in the words of the example, such as "One dot is one pupil"
- All dots are round in the image (not only in data units) and have the same size, also across groups
- The lowest dot of a stack touches the baseline and every further dot touches the one below it, without overlap and without a gap. Touching dots stay countable and do not run together into one area: a thin edge in the page color around each dot does this and does not count as a gap
- Dots of neighboring stacks never overlap. A dot is as wide as its bin (for coarse values, as wide as one recording step), or narrower where the tallest stack would otherwise not fit the height of the plot; then neighboring stacks stand apart with a gap between them, which is right
- Values recorded in steps so coarse that they often repeat, such as half hours of sleep or small counts, stand exactly above their value, one stack per value. Values that rarely repeat, because they are recorded finely or spread widely (waiting times from 5 to 90 whole minutes), are grouped into bins of equal width: the stack stands at the center of its bin, halfway between the two borders of the bin, and the plot states the bin width with its unit, for example "Bin width: 0.5 kg". As a rough guide, measured over all groups together and without a lone outlier, values that span up to about 25 recording steps get one stack per value, values that span more than about 60 are grouped, and in between both are fine. A value on the border of two bins belongs to the bin on the right, also with decimals: with a bin width of 0.2, the value 0.6 belongs to the bin from 0.6 up to 0.8
- The classic method, which starts each bin at the smallest value not yet placed and centers the stack on its values, is right as well, as long as neighboring stacks are moved apart where they would overlap
- The horizontal axis is a number line with numeric ticks and an axis label with the unit, not a list of categories: values that do not occur leave an empty place, and an outlier stands at its true distance
- With one group, the dots take brand green. With several groups, each group has its own baseline, one below the other, with enough room above each for its tallest stack, on one shared number line with the same bins and the same dot size; the groups take the Imprint colors in order, and the group name with its number of observations (for example "Class A (n = 28)") stands at its baseline, for example beside the start of the line or just below it, so no legend is needed. The label does not touch the baseline, an axis line or a dot; a faint grid line may pass behind it
- A vertical axis is not needed. If one is drawn, it counts dots, so the tick 5 is level with the upper edge of the fifth dot; a bare vertical axis line without numbers is left out. Faint vertical grid lines at the ticks of the number line are not a vertical axis and are fine
- The order of the dots inside a stack carries no meaning; a dot needs no label of its own
- Check values: the 40 answers to "How long does it take you to eat breakfast?" at [Math is Fun, Dot Plots](https://www.mathsisfun.com/data/dot-plots.html), in whole minutes, give stacks of 6, 2, 3, 5, 2, 5, 0, 0, 2, 3, 7, 4 and 1 dots over the values 0 to 12, with an empty place at 6 and 7. The same values, grouped only to check the binning, in equal bins of three whole minutes (from 0 up to 3 with the values 0, 1 and 2, from 3 up to 6 and so on) give 11, 12, 2, 14 and 1, with the stacks at 1.5, 4.5, 7.5, 10.5 and 13.5
- Differs from the existing `histogram-basic` spec, whose bars hide the single cases, and from `swarm-basic` and `strip-basic`, which spread the points around the line of a category instead of stacking them on a baseline. `dot-matrix-proportional` fills a grid without a number line, and the Cleveland dot plot, a name that `dumbbell-basic` uses, shows summary values per category and not single observations
- Reference: [Dot plot (statistics), Wikipedia](https://en.wikipedia.org/wiki/Dot_plot_(statistics))

## What a good version looks like

- A good version shows: one round dot per observation, all of one size, stacked from the baseline so that each dot touches the one below it, dots of neighboring stacks never overlap and touching dots can be told apart and counted.
- A good version shows: a numeric number line with its unit on which values that do not occur leave an empty place and an outlier stands at its true distance from the rest.
- A good version shows: the short text that one dot is one observation in the words of the example, and the bin width with its unit wherever values are grouped into bins.
- A good version shows: where there are several groups, one baseline per group on the shared number line, each labeled with its name and its number of observations, with dots of the same size and the same bins in every group.
- Expected, not a defect: stacks of a single dot, empty places on the number line, lumpy or lopsided stack outlines, groups whose tallest stacks differ a lot, and gaps between neighboring stacks where the dots are narrower than their bin.
