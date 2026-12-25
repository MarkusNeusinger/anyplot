# raincloud-basic: Basic Raincloud Plot

## Description

A raincloud plot combines three visualization elements—a half-violin (the "cloud"), jittered strip points (the "rain"), and a box plot—to provide a comprehensive view of data distribution. This hybrid approach shows distribution shape, summary statistics, and individual observations simultaneously, addressing the limitation of box plots that can hide multimodal distributions. Allen and colleagues (2019) describe it under this name: one of the two identical halves of a violin plot gives way to a box plot and the raw data.

## Applications

- Comparing treatment effects across experimental groups in clinical trials
- Visualizing response time distributions in psychology experiments
- Analyzing score distributions across different conditions in A/B testing
- Presenting survey scores by demographic group

## Data

- `category` (categorical) - Group labels for comparison on the categorical axis
- `value` (numeric) - Continuous variable values shown on the value axis
- Size: 20-300 observations per category, 2-6 categories
- Example: one quantity with its unit, measured once on each of many individuals or items in a few groups worth comparing; where the quantity allows it, at least one group has a shape that its box alone would hide or only hint at, such as two subgroups, a gap or a long tail

## Notes

- Horizontal orientation is required: categories on the y-axis and values on the x-axis; "above" and "below" always mean up and down on the screen
- For each category, the cloud (a half violin) rises upward from the category baseline, the height of its label, or from a little above it so that the box hides no dip; the box plot sits centered on the baseline; the rain (jittered points) falls below the box, like rain from a cloud
- Show only the upper half of the violin, never a full one; it ends at or near the outermost points and never runs over values that cannot occur, such as times below zero; a category with only a handful of values can go without cloud and box
- Spread the rain only up and down, in a narrow band no taller than the clouds, with points small and translucent enough that, as far as their number allows, the rain reads as single points and not as one solid band
- Draw the box plot with a median line, a box from the first to the third quartile, and whiskers that each end at an observation, usually the last one within 1.5 box lengths of the box; keep the whiskers visible against the edge of the cloud

## What a good version looks like

- A good version shows: the horizontal orientation the Notes require, categories on the y axis and values on the x axis, and for each category a cloud rising upward, a box plot on the baseline with a visible median, quartiles and whiskers that each end at an observation of its rain, and the rain below.
- A good version shows: a cloud that agrees with its rain: it reaches from about the lowest to about the highest point, shows the group's overall shape rather than a bump per point, and ends at or near the outermost points, not trailing far beyond them as a flat colored strip and never covering values that cannot occur.
- A good version shows: the cloud clipped to a single half, as the Notes ask, with its flat edge on the baseline or a little above it; the box may cover the foot of the cloud but leaves its peaks and dips readable; the rain falls below the box rather than onto it; and each category keeps clear of its neighbors.
- A good version shows: every rain point at its value on the value axis, translucent and spread only up and down, as the Notes ask, so the rain forms a narrow band under its box.
- A good version shows: the basic variant's cloud, box and rain for each category, and, besides these three, no mean markers, reference or mean lines, lines connecting categories, highlighted categories or bands, or callouts.
- Expected, not a defect: slightly uneven, skewed or multimodal clouds of equal or different height, cut off upright at or just beyond the outermost points, or thin toward a lone point; rain that overlaps where values are dense; jitter offsets; a box over the foot of its cloud that hides no dip; points past the whiskers.
