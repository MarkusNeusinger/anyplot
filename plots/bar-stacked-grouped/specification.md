# bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)

## Description

A grouped stacked bar chart places several stacked bars side by side within each category, one stack per group, and splits every stack into the same components. It lets a viewer compare stack totals across groups and categories and, at the same time, see how each total is composed. Business reporting, survey analysis and energy or budget planning use it, for example to set budget against actual spending per department or to compare several scenarios per target year.

## Applications

- Electricity generation by source (wind, solar, gas, coal, nuclear) in two or three scenarios for each target year
- Budget and actual cost per department, each stack split into staff, material and services
- Answers to a survey question per age group in two survey waves, each stack split into the answer options

## Data

- `category` (string) - one cluster of stacks, for example 2030
- `group` (string) - one stack inside the cluster, for example Scenario A
- `component` (string) - one segment of the stack, for example Wind
- `value` (numeric, zero or more) - size of the segment, for example 42 (TWh)
- Size: 3 to 5 categories, 2 or 3 groups and 3 to 5 components, one row per combination, so 18 to 75 rows
- Example: electricity generation in TWh for the target years 2030, 2035, 2040 and 2045 under the scenarios Reference, Accelerated and Net Zero, split into wind, solar, hydro, gas and coal

## Notes

- All stacks rise from one zero baseline on a shared value axis
- The components have the same order and colors in every stack, and a legend or direct labels name them
- The groups have the same order in every category
- The gap between categories is clearly wider than the gap between the stacks of one category; stacks of one category may touch or nearly touch
- Each stack carries its own group label, because color already stands for the component; the category label belongs to the whole cluster and is centered under it, for example as a second axis tier below the group labels
- Group names are short enough to stand horizontally under their stack, or they wrap onto two lines; where they are longer, the stacks carry the codes A, B and C in the order of the groups, and a key names the codes
- Stack totals are computed from the segments, not read from a column; a total above each stack is optional and equals the sum of its segments
- A component with the value zero leaves no segment and no label; a component above zero keeps its true height and is not hidden by the separator line: where a segment is thin, the line gets thinner or is left out
- Differs from `bar-stacked`, which has one stack per category and no group role, and from `bar-grouped`, whose side-by-side bars are never split; this chart needs three categorical roles at once
- Reference: "Clustered and Stacked Column and Bar Charts" (https://peltiertech.com/clustered-stacked-column-bar-charts/)

## What a good version looks like

- A good version shows: every stack rising from one shared zero baseline on an untruncated value axis, each segment starting where the one below it ends, so the top of a stack is its total.
- A good version shows: the stacks of one category side by side as a cluster, with a visibly wider gap between clusters than between the stacks inside one, and the groups in the same order in every cluster.
- A good version shows: one distinct color per component, in the same stacking order and color in every stack, named in a legend or by direct labels, with neighboring segments distinguishable in both themes.
- A good version shows: a group label under or on each stack and one category label centered under each cluster, so a viewer can name any stack without relying on color.
- A good version shows: totals, if drawn, above each stack and equal to the sum of its segments, and no segment or label for a component whose value is zero.
- Expected, not a defect: stacks of unequal height, thin segments for small components and none where a component is zero, and upper segments that start at different heights from stack to stack because the segments beneath them differ.
