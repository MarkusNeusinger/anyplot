# bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier

## Description

A vertical bar chart whose value axis skips one empty range, so that small values stay readable beside one or a few far larger ones. Break marks on the axis and on every bar that crosses the gap show where the scale jumps, and every bar carries its value as a label. Laboratory scientists, operations teams and report authors use it when one value dwarfs all others and an unbroken axis would flatten the rest to slivers.

## Applications

- Bacterial counts at several water sampling sites, one of them contaminated
- Response times of several web services, one of which is overloaded
- Daily visitors of small town museums beside the one with a special exhibition
- Wear of several coatings in a materials test, one of which fails early

## Data

- `category` (string) - one bar, for example `Site A`
- `value` (numeric, zero or more) - the height of the bar, for example 12 (colonies per 100 ml)
- Size: 5 to 12 categories, one row each, with one outlier, or two to three outliers that differ from each other by less than half the range of the lower part of the axis
- Example: eight water sampling sites `Site A` to `Site H` with 12, 27, 0, 41, 940, 18, 33 and 9 colonies per 100 ml; the two limits of the skipped range are not columns; the code takes them from the widest gap between the sorted values (here 41 to 940) and rounds them to whole ticks clearly inside it, here 60 and 920

## Notes

- The skipped range is empty: every value lies clearly below its lower limit or clearly above its upper limit, so no bar ends inside the gap or at its edge
- The lower part of the axis starts at zero. Both parts are linear with the same length per unit and the same tick step, so equal differences look equal on both sides of the gap
- The lower part takes at least half of the axis height, because the small values are the ones to compare; the upper part runs from the upper limit to a little above the largest value, with room for its label
- There is one gap only. Several outliers all cross it, and their differences are readable in the upper part
- The gap is a short visible space between the two parts and stands for no units: the length of a cut bar is counted without it
- The value axis is drawn as a line, and two short parallel slashes interrupt it at the gap, one at the top end of the lower part and one at the bottom end of the upper part. They read as a break and not as tilted ticks, so they are clearly sloped and clearly longer than a tick mark, and they run through no tick label
- Every bar that crosses the gap is cut at the same height as the axis and carries two parallel slashes in the tone of the axis slashes, one at each cut end. They may be short or run with a gentle slope across the full width of the bar; both are correct, as long as neither slash reaches the other piece. A bar that ends below the gap has no mark
- The slashes on the bar may be flatter than those on the axis. The cut end may be flat or follow its slash; a sloped end crosses the level of the limit or meets it at one corner, so the bar still reads as cut at the limit
- The cut is a real gap in which the background shows. The two pieces of a cut bar have the same width, color and horizontal position
- Tick labels stand on both sides of the gap and none inside it. The last label below and the first label above do not touch. Gridlines, if drawn, stop at the gap as well
- Every bar carries its value as a label at its top, because the length of a cut bar no longer compares with the others; a cut bar's label sits above its upper piece. A category with the value zero keeps its place and shows the label 0 on the baseline
- A short text in the plot names the skipped range, for example "Axis skips 60 to 920", with or without the unit; it may stand near the gap or as a subtitle or caption, as long as it touches no bar or label
- If the bars have hover text, both pieces of a cut bar have it too. Every hover text gives the category and its full value, and no helper name such as "Lower piece". The gap shows either nothing or the text of its bar
- All bars have one color, or the cut bars have an accent color; such an accent repeats what the break marks say and needs no legend. The break marks have a neutral tone that no bar has
- Categories keep the order of the data or are sorted by value; both are correct. Their names stand horizontally under the bars, and a long name wraps onto a second line
- A cut bar looks shorter than its value deserves. This is the known cost of the chart and not a defect, as long as the marks, the labels and the text make it plain
- Check values: with the limits 60 and 920, the two pieces of a bar of 940 are together 60 + 20 = 80 units long, not counting the gap between them. That is 6.7 times the length of a bar of 12, although the value is 78 times as large
- Differs from the existing `bar-basic` and `bar-horizontal` specs, which keep one unbroken axis from zero, so that bar length is always proportional to the value
- References: https://matplotlib.org/stable/gallery/subplots_axes_and_figures/broken_axis.html for the slashes and the equal scale on both sides, and the chart titled "Panel Break" in https://blogs.sas.com/content/graphicallyspeaking/2012/05/31/broken-y-axis/ for bars. That chart has no break marks, which are required here

## What a good version looks like

- A good version shows: one value axis in two linear parts with equal scale and tick step, the lower part from zero taking at least half the height, interrupted by parallel slashes at the gap.
- A good version shows: every bar that crosses the gap cut at the axis's gap height and marked by neutral slashes, the background visible in the cut, both pieces aligned in width, color and position.
- A good version shows: a value label on top of every bar, a 0 on the baseline where a category has the value zero, and a short text in the plot that names the skipped range.
- A good version shows: tick labels on both sides of the gap and none inside it, the last one below and the first one above clear of each other.
- Expected, not a defect: a cut bar whose drawn length looks far too short for its value beside the small bars.
- A good version shows: where a cut bar looks short, its value label, its break marks and the skip text make its true size plain at a glance.
