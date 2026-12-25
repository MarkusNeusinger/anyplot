# ridgeline-basic: Basic Ridgeline Plot

## Description

A ridgeline plot shows how one numeric variable is distributed in several groups: one density curve per group, each on its own baseline, stacked so that neighboring curves partly overlap like a chain of mountain ridges. This lets a reader compare many distributions in little space. The older name joy plot comes from the band Joy Division, whose 1979 album cover stacks a pulsar's radio pulses in a similar way.

## Applications

- Showing how a distribution shifts, widens or splits from one period to the next
- Comparing test scores or incomes across age groups, regions or professions
- Visualizing population age distributions across different regions
- Ranking kinds or places by their typical value while showing how much each of them varies

## Data

- `value` (numeric) - The continuous variable to visualize as density curves
- `group` (categorical) - The grouping variable that creates separate ridges (5-20 groups recommended)
- Size: 50-500 observations per group for smooth density estimation
- Example: One measured quantity in several groups that either have an order of their own, such as periods, levels or age bands, or are ranked by their typical value, such as places, kinds or activities; the groups usually differ in spread as well as in position, and carry the skew, second peak or limit their subject really has

## Notes

- Let neighboring ridges overlap partly: the tallest usually rises to one and a half to three times the spacing between two baselines, low and wide ones may stay below the next. Unless the fills are clearly see-through, each ridge lies in front of the one above it. Every peak stays in view
- Y-axis should display group labels, each at its ridge's baseline, rather than numeric values
- Color all ridges alike, or along one ramp by the groups' order or typical value; groups without an order of their own may take distinct colors as long as none repeats. Where the groups run in a circle, as months do, one color or the typical value suits a little better, but the order is no mistake
- Keep the groups' own order where they have one, such as time, age or grade; otherwise order them by their typical value, such as the median. Either end may be at the top
- All ridges share one density scale, so a group whose values lie close together stands taller than one whose values spread out. Only where one or two very narrow groups would flatten all the others may every ridge be drawn equally tall, and a few words in the chart then say so
- Where the values have a natural limit, such as zero for a duration, no ridge runs visibly past it; a ridge may end there in a step
- Where a group has too few values for a smooth curve, mark its values on its own baseline instead of a curve; such a group does not set the density scale of the others

## What a good version looks like

- A good version shows: one density curve per group over a shared horizontal value axis, each on its own baseline, with the baselines stacked at even spacing up the vertical axis.
- A good version shows: a vertical axis that carries the group labels, each at its ridge's baseline, rather than numeric density values, as the Notes ask.
- A good version shows: neighboring ridges that partly overlap, as the Notes ask, the taller ones rising clearly past the baseline above them, with every ridge's peak in view and its outline easy to follow in both themes.
- A good version shows: groups in the order the Notes ask for, from top to bottom or from bottom to top: their own order where they have one, such as time, age or grade, otherwise by typical value.
- A good version shows: the basic variant's ridges, in one color or in the colors the Notes allow, and besides the ridges no rug or points, histogram bars, quantile, mean or other reference lines, highlighted ridges or bands, or callouts.
- Expected, not a defect: ridges that cover part of the ridge above them, low and wide ridges that end below the next baseline, skewed or two-peaked shapes, tails that taper out or end in a small step where the data run out, and no axis for the density, because shapes, positions and relative heights are compared.
