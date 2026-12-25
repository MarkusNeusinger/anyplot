# curve-hype-maturity: Technology Hype Curve with Maturity Phases

## Description

A hype curve shows how expectations of a new technology change over time: they shoot up to a peak, drop into a trough and then climb slowly to a lasting plateau. Technologies sit on this fixed curve as labeled points placed by their maturity, and each marker's color and shape show how many years the technology still needs to reach the plateau. Strategy teams, research planners and teachers use it to discuss when to try, wait for or adopt something new. The chart pictures judgments, not measurements: the curve is a drawn idea, and only the order of the technologies along it and their year classes carry information.

## Applications

- Deciding in a strategy workshop which technologies a company tests now and which it leaves for later
- Summarizing how mature the new methods of one field are, for example in medical imaging, energy storage or crop farming
- Teaching in a course on innovation why early enthusiasm is often followed by disappointment

## Data

- `technology` (string) - the name shown at the point, a general term or an invented one, for example "Solid-state batteries"
- `position` (numeric, 0 to 1) - the place along the time axis from the start of the curve (0) to its end (1), for example 0.34
- `years_to_plateau` (ordered categorical) - one of four classes in this order: "Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"
- Size: 10 to 16 technologies from one field, with at least one in every phase and at least three of the four year classes; where the title names the field, every row belongs to it
- Example: energy storage, with technologies such as Solid-state batteries, Sodium-ion cells, Iron-air storage, Flow batteries, Gravity storage, Liquid air storage, Thermal sand storage, Second-life battery packs, Vehicle-to-grid charging, Hydrogen salt caverns and Lithium iron phosphate packs
- The curve is a formula in the code and the four limits between the phases are constants in it. The height of a point and its phase follow from `position` and are not columns: the height is the curve's value at `position`, and the phase is the one whose interval contains `position`

## Notes

- The curve is one smooth line that fills the time axis from end to end, apart from a small margin; it starts low, rises steeply to a single peak, falls to a single trough, then rises more gently and levels off. The plateau is higher than the trough and lower than the peak, and the curve has no other bumps. Any formula that gives this shape is fine, for example a narrow bell for the peak added to a slow logistic rise for the plateau
- The curve is drawn in one of the theme's text inks or the `muted` anchor, not in a palette hue, because color carries the year class only
- Five phases are named below the time axis, in this order and with these words: Trigger, Peak, Trough, Recovery, Plateau. Each name sits centered under its phase, in one row between the axis and the axis title "Time". Four thin vertical lines in the `muted` anchor mark the limits between the phases, run the height of the plot area and lie behind the curve and the markers. The highest point of the curve lies inside the Peak phase and the lowest point after it inside the Trough phase, and the curve levels off inside the Plateau phase
- The phases get no fills or colors of their own, so color has one meaning
- Every marker is centered exactly on the curve at its `position`, drawn above the curve so the line passes under its center. Labels move to make room; markers never do
- Each label is the technology's name in the theme's text ink, not in its class color. It stands next to its own marker, or is tied to it by a thin line in the `muted` anchor that runs from the label to the marker's edge. A name plainly nearer to another marker than to its own always has such a line, long enough to see. These lines may cross the curve, but not each other, other markers or other labels. On the steep flanks a label goes to the side that has room. No label lies on the curve, on another marker or label, on the phase names or on an axis line
- A label or the short text about illustrative positions may cross a thin phase line; the name of a technology stays on one line where it fits and may break once where it does not
- Every technology has its own position, far enough from its neighbors that their markers do not cover each other, and none lies on or touches a limit between two phases
- Years to plateau is an ordered scale: the four classes take four even steps of the marks ramp of `imprint_seq` for the render's theme, at ramp positions 0, 1/3, 2/3 and 1, with "Under 2 years" at position 0 and "Over 10 years" at position 1. Each class also has its own marker shape. A class missing from the data keeps its step and its legend entry, so the colors stay the same whatever the data holds
- The legend is titled "Years to plateau" and lists the four classes from "Under 2 years" to "Over 10 years", each entry with its class's color and shape
- The year class is a judgment of its own and does not follow from the position: technologies mature at different speeds, so neighbors on the curve may belong to different classes, and the example data shows at least one such pair. Where a technology is real, its place is plausible: one whose wave of attention has long passed, or that has long been routine, stands to the right of the curve's highest point
- A technology in the Plateau phase belongs to "Under 2 years", because it has arrived
- The axes are titled "Expectations" (vertical) and "Time" (horizontal) and have no numbers, ticks or gridlines, because neither has a scale. For the same reason no hover text gives a raw position or height. Axis lines, with or without an arrowhead at their far end, may be drawn or left out
- A short line inside the plot area, in a corner where it covers no curve, marker or label, reads "Positions are illustrative assessments" or words to that effect
- Technology names are general terms or invented, never products, companies or brand names. The best-known version of this curve goes by a name that a research company uses as a trademark, so the title, the phases and the labels use general words only, for example "Hype Curve of Energy Storage" as the optional descriptive title
- Differs from `radar-innovation-timeline`, which sorts technologies into rings and sectors without a curve, and from `scatter-annotated`, where both coordinates of a point are data; here the curve gives the height
- References: https://de.wikipedia.org/wiki/Hype-Zyklus (axes and phases, in German) and https://www.envisioning.com/hindsight/findings/hype-cycle (classes of years to plateau)

## What a good version looks like

- A good version shows: one smooth curve with a single peak, a single trough and a plateau between the two in height, in text ink or muted gray, with its highest point inside the Peak phase and the lowest point after it inside the Trough phase.
- A good version shows: the five phase names Trigger, Peak, Trough, Recovery and Plateau in one row under the time axis, each centered under its phase, with four thin vertical lines between the phases and no phase fills.
- A good version shows: every marker centered on the curve at its position, inside one phase and clear of the phase lines, in its class's step of the sequential Imprint marks ramp and its class's own shape, with a legend titled "Years to plateau" in the order from shortest to longest.
- A good version shows: every technology name in text ink beside its own marker or tied to it by a thin leader line; where labels crowd near the peak or on the steep flanks, they move to the side with room, their leader lines cross no other leader line, marker or name, and no label lies on the curve.
- A good version shows: axes titled "Expectations" and "Time" without numbers, ticks or gridlines, and a short line inside the plot saying the positions are illustrative assessments.
- Expected, not a defect: axis titles without units and axes that cannot be read off, neighbors on the curve in different year classes, uneven spacing of the technologies along the curve, and long leader lines where labels crowd near the peak.
