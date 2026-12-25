# pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar

## Description

A pie chart that merges its smallest categories into one slice, with a stacked bar beside the pie that splits this slice back into those categories. Two thin connector lines join the merged slice to the bar, and the bar is drawn at a larger scale than the pie, so the small shares become readable without a crowd of thin slivers. Authors of business and public reports use it when a few large and several small shares of one whole must all stay readable.

## Applications

- Annual budget of a sports club, with the small cost items in the bar
- Composition of household waste, with the rare materials in the bar
- Electricity generation of a region by source, with the minor sources in the bar
- Reasons for calls to a service desk, with the rare reasons in the bar

## Data

- `category` (string) - one share of the whole, for example Insurance
- `value` (numeric, above zero) - its amount, in the same unit for all categories, for example 4.8
- Size: 6 to 10 categories, one row each, with 3 to 5 in the pie and 3 to 5 in the bar
- Example: a sports club budget in thousands with Salaries 46, Facilities 27, Travel 13, Insurance 4.8, Equipment 3.9, Medical 3.1 and Admin 2.2; how many of the smallest categories move to the bar is a constant in the code (here 4), not a column, and the merged slice is calculated and has no row of its own

## Notes

- The bar holds the smallest categories, and no category appears in both parts. If the next category has the same value as the last one moved, it moves too
- The merged slice equals the sum of the segments in the bar and is labeled as such, for example "Other 14.0%"
- Every label gives the name and the share of the whole pie, also in the bar, so the labels of the segments add up to the label of the merged slice. All labels use the same number of decimals: whole percents only where they add up (the segments to the merged slice, the pie to 100), otherwise one decimal; one decimal is always allowed. A difference that remains in the last place is rounding and not an error
- The pie is a true circle with the bar to its right. It is turned so that the middle of the merged slice points straight at the bar, to the right. The other slices follow clockwise from there, the largest first, starting at the lower edge of the merged slice
- The pie slices take Imprint colors in canonical order, the largest slice first; the merged slice takes the next color, which no other slice uses
- The segments have lighter and darker shades of the merged slice's color, derived from that one hue. Neighboring segments are easy to tell apart, and none fades into the page in either theme. A label on a slice or segment takes the theme ink that contrasts more with its fill
- The shades may run from light at the top to dark at the bottom or the other way round; both are correct. They are preferably the same in both themes, so that a segment keeps its color; a separate set for each theme, in which no segment fades into its page, is also correct
- The two connector lines start at the outer corners of the merged slice, where its straight edges meet the rim. The upper line ends at the upper corner of the bar's near (left) side, the lower line at its lower corner. Both touch the slice and the bar, and they do not cross. A thin strip of page color between the end of a line and the slice or the bar, such as the outline that separates the pieces leaves, counts as touching
- The merged slice may be pulled out a little, and the connector lines then start at its moved corners. No other slice is pulled out; both an exploded and a joined merged slice are correct
- The bar stands upright, centered on the middle height of the pie. It is taller than the vertical distance between the merged slice's two corners, so that it magnifies the slice, and not taller than the pie's diameter
- The segments fill the bar completely, with at most a thin separating line between them, their heights are proportional to their values, and the largest is on top, the smallest at the bottom
- The bar has a larger scale than the pie, so its heights compare only with each other. Neither part has an axis, tick labels or gridlines, and there is no legend
- Each name and share stands in or beside its own slice or segment and touches no connector line. A segment that cannot hold its text, in height or in width, has its label to the right of the bar at the segment's height, with a short leader line where the label would otherwise not clearly belong to it
- Where the shares could also be counted in another way with clearly different results, such as by number instead of by mass, the title or a subtitle preferably makes clear which one is shown; a word such as spending or area is enough, and a picture without it is still correct. The total with its unit may stand there too
- Where hover text opens on a slice or segment, it gives the name and the share or amount, rounded for reading; one box that lists all segments of the bar with their names and values is also correct. If the slices have hover text, the segments have it too
- No click moves a slice, so the merged slice always meets its connector lines
- The connector lines are thin and have a neutral tone, such as the `muted` or `neutral` anchor
- Check values: with 46, 27 and 13 in the pie and 4.8, 3.9, 3.1 and 2.2 in the bar, the merged slice is 14.0 percent and spans 50.4 degrees, 25.2 degrees above and below the direction to the bar. The segment labeled 4.8 percent fills 34.3 percent of the bar's height. These follow from the arithmetic of the example data (4.8 / 14.0 and 0.14 × 360 degrees), and an implementation computes them, never hard-codes them
- Differs from `pie-basic`, a single pie in which small categories stay thin slices, and from `donut-nested`, which splits every parent in an outer ring at the same scale, so small parts stay small. `bar-stacked-percent` compares several bars that each show a whole, while here one bar shows a part of the pie
- Reference: https://support.microsoft.com/en-us/Excel/explode-or-expand-a-pie-chart

## What a good version looks like

- A good version shows: a round, undistorted pie whose merged slice, labeled as the sum of the bar, points straight at an upright stacked bar to its right.
- A good version shows: two thin neutral connector lines from the merged slice's two rim corners to the upper and lower corners of the bar's near side, touching both and not crossing.
- A good version shows: bar segments that fill the bar completely, sized by value with the largest on top, in shades of the merged slice's own color, distinguishable from each other and from the page in both themes.
- A good version shows: a name and a share of the whole on every slice and segment, without a legend, with the segment labels adding up to the merged slice's label; where a segment is too small for its text, the label sits right of the bar at its height.
- A good version shows: no axes, ticks or gridlines on either part, and at most the merged slice pulled out of the pie.
- Expected, not a defect: bar segments that look larger than the merged slice they split, because the bar has its own larger scale, and a last-place rounding difference between the segment labels and the merged slice's label.
