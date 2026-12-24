# line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes

## Description

The graph of y = f(x) as it appears in a mathematics textbook: the axes cross at the origin, the curve breaks where the function jumps or has no value, and its roots, turning points and asymptotes are marked and labeled. It shows at a glance where a function is zero, where it is highest or lowest and how it behaves at its limits. Teachers, students, scientists and engineers use it to check a formula or to explain it.

## Applications

- Worksheets and lectures on curve sketching in school and university mathematics
- Showing where the electric potential along a line through a larger positive and a smaller negative charge is zero, where it peaks and where it grows or falls without limit
- Finding, on a graph of vibration amplitude against speed, where a tuned absorber keeps a machine still and where its shaking would grow without limit

## Data

- `segment` (integer) - unbroken piece of the curve, counted from the left, for example 2
- `x` (numeric) - position on the horizontal axis, for example 2.0
- `y` (numeric) - value of the function at `x`, for example 4.0; at an open end, the value the curve approaches
- `point` (string) - root, y-intercept, maximum, minimum, open end or filled end; a point that is several of these has one row with all its names, for example root and maximum; empty on all ordinary rows
- Size: one function with 200 to 1000 rows per segment; every key point has its own row at its exact coordinates
- Example: f(x) = x²/(x − 1) over about −4 ≤ x ≤ 6, in two segments split at x = 1. The formula and the asymptotes are constants of the script, not columns

## Notes

- The chosen function has at least one root, one turning point and one break in the plotted range, and at least one asymptote that shows as a dashed line away from the axes. The break is a jump or a vertical asymptote, which can be that same dashed line. The asymptote can be vertical, horizontal or oblique, and the function need not be a fraction: exponential, logarithmic, trigonometric and piecewise functions qualify too if they meet this, also with a real quantity on each axis.
- For a real quantity, the title, a subtitle or the axis names say what the function describes; at a jump, they or a short note beside it preferably say what changes there. Letters other than x and y that the formula uses for the two quantities stand in the axis names. The amounts are plausible and the plotted range stays within what the model describes; a textbook idealization is fine.
- The key points and the open and filled ends are computed from the formula (analytically or numerically), never typed in as constants.
- The axes cross at (0, 0), each axis line runs across the whole plot area and ends in an arrowhead on its positive side, and the axis name stands beside that arrowhead. For pure numbers the names are x and y without a unit, as in textbooks; a real quantity is named with its unit. No box frame, neither drawn nor formed by grid lines along the plot edges, and no separate axis titles at the edges.
- Tick labels stand beside the axis lines, and the origin has one 0 or none. A tick label that the curve or an asymptote would run through moves aside or to the other side of its axis, or is left out where an asymptote's equation or a nearby key point already marks the place. A light grid is allowed but not required, and the two axes may use different scales.
- The pieces of the curve are never joined across a break: each `segment` is drawn as its own line. Next to a vertical asymptote each piece runs to the edge of the plot area and is cut off there, so the sampled x values come close enough to the asymptote that y leaves the shown vertical range; the piece does not stop short of the edge.
- The vertical range is chosen so that the turning points stay clearly visible, although the curve leaves the plot near a vertical asymptote.
- Asymptotes are dashed, lighter than the curve (a muted ink or a translucent tone), and each is labeled with its equation, for example x = 1 or y = x + 1, in text placed next to its own line. An oblique or horizontal asymptote runs across the whole plot area. An asymptote that coincides with an axis is still labeled, but needs no dashes, because the axis line stands for it.
- At a jump, a filled circle marks the end that belongs to the graph and a hollow circle (a ring in the curve's color with a page-colored center) the end that does not, both centered at the same x on the ends of their pieces. No other marker is hollow. The filled and hollow circles follow the textbook convention and need no legend.
- Every root, turning point and y-intercept in the plotted range is a filled marker on the curve at its calculated coordinates, drawn opaque and whole on top of the axis lines, tick marks and leader lines, with a label that names it and gives its coordinates, for example local minimum (2, 4). Where the graph is higher or lower elsewhere in the plotted range, local maximum or local minimum is clearer; the plain name is not a mistake. The two ends at a jump need only their coordinates, for example (1, 4). Points that coincide share one marker and one label with all their names, for example root, y-intercept and local maximum (0, 0). Coordinates are rounded to at most two decimals, or to two significant digits where a value is smaller than that, and whole numbers show no decimals.
- Each label stands next to its own marker, off the curve, the asymptotes and the tick labels; a thin leader line from label to marker is allowed where the label has to move further away.
- The formula is printed once near the curve, away from the axes and the labels, with real superscripts and minus signs and no raw markup such as `^`, `**` or `$`. A fraction may use a slash, and a function in pieces may show one formula per piece next to that piece.
- The curve is one solid line in the first Imprint color, with all pieces in that color. The plot needs no legend, because the curve, the asymptotes and the points carry their own labels.
- Hover text, where a version has it, gives the position under the pointer with the axis names and units, or a key point's name and coordinates as printed.
- Check values: x²/(x − 1) has a local maximum at (0, 0), which is also its root and y-intercept, a local minimum at (2, 4) and the asymptotes x = 1 and y = x + 1; x²/(1 − x²) has the asymptotes x = −1, x = 1 and y = −1 ([source](https://openstax.org/books/calculus-volume-1/pages/4-6-limits-at-infinity-and-asymptotes)); as a check of jump ends only, since it has no asymptote, x + 3 for x < 1 and (x − 2)² from x = 1 on has a hollow circle at (1, 4) and a filled one at (1, 1) ([source](https://openstax.org/books/calculus-volume-1/pages/1-2-basic-classes-of-functions))
- Differs from `line-parametric`, which draws x(t) and y(t) as curves that can loop and sets graphs of y = f(x) aside; from `line-basic`, which joins measured values with one unbroken line; and from `scatter-complex-plane`, which has axes through the origin but shows points.
- Reference: https://openstax.org/books/calculus-volume-1/pages/4-6-limits-at-infinity-and-asymptotes

## What a good version looks like

- A good version shows: two axis lines crossing at the origin, each ending in an arrowhead on its positive side with its name beside it, and tick labels beside the axis lines with at most one 0 at the origin.
- A good version shows: each piece of the curve drawn on its own, never joined across a break, and running to the edge of the plot area next to a vertical asymptote.
- A good version shows: at least one dashed asymptote away from the axes, every asymptote lighter than the curve and labeled with its equation next to its own line, and the equation written at the axis where an asymptote lies on it.
- A good version shows: every root, turning point and y-intercept as a filled marker on the curve at its calculated coordinates with its names and coordinates, one shared marker and label where points coincide, and at a jump a filled and a hollow circle at the same x.
- A good version shows: the formula near the curve, with real superscripts where it has powers, clear of the axes and the point labels.
- Expected, not a defect: a curve cut off at the top or bottom edge of the plot area near a vertical asymptote, axes named only x and y for a function of pure numbers, a tick label left out beside a key point, a plain maximum or minimum for a local one, no legend, and no frame around the plot.
