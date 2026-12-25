# polar-basic: Basic Polar Chart

## Description

A polar chart places each value by an angle (theta) and a distance from the center (radius). It suits values that belong to a direction, and cycles whose end meets their beginning. The outline or the cloud of points shows at a glance which directions or times stand out; exact values and close comparisons are easier to read on straight axes. Unlike in a radar chart, the angle is itself a quantity; unlike in a rose chart, each value stands at one angle instead of filling a sector as a wedge. How often each sector occurs, as in a wind rose, belongs in a rose chart.

## Applications

- Showing how strongly a device sends, receives or shines in each direction
- Placing single observations by their bearing and distance from one viewpoint
- Following a value through one repeating cycle, such as the hours of a day or the months of a year
- Checking the outline of something round, such as a machined part

## Data

- `theta` (numeric) - position around the circle: an angle in degrees or radians, or a step of a cycle such as the hour of the day or the month as a number, where one full cycle is one turn
- `radius` (numeric) - distance from the center, the measured value
- `category` (string, optional) - labels or groups for data points
- Size: 12-100 points; a smooth curve can have up to 360, one per degree
- Example: one reading per angle step over a full turn or part of one, with believable changes from one reading to the next, or a few dozen single observations, each with its own angle and value

## Notes

- Value labels stand at the rings, best in a direction with little data; the title, a subtitle or a scale title names what the radius measures, and its unit, if it has one, stands there or at the ring labels
- Angular labels stand at regular steps and read in the unit of the angle, such as degrees, fractions of π, compass directions, hours or months
- Clock, calendar and compass angles run clockwise from the top (midnight, January, north); angles from the front of a device or vehicle usually have 0° at the top; all others run counterclockwise from the right, unless their field does it differently
- The center is zero for counts, distances and other amounts, even if small values crowd there, unless they differ little for their size; otherwise, as for temperatures, decibels or negative readings, it is a round value at or below the smallest one, or a stated decibel floor that cuts off deep nulls
- Readings that follow each other around the circle, one per angle, hour or month, are usually joined by a line in angle order, closed after a full turn and open across a stretch without readings; single observations, each with its own angle and value, stay points without a line
- A light fill is an option where the center reads zero; even then its area overstates large values, because twice the radius covers four times the area

## What a good version looks like

- A good version shows: every observation at its own angle and radius, never moved or smoothed off its value, as loose points or, where readings follow each other around the circle, as a line in angle order, closed after a full turn, open across an empty stretch. Markers, rims included, leave it readable as one line.
- A good version shows: round rings with one scale in every direction, the last one beyond the largest value or less than a ring step short of it, fainter than the data yet visible in both themes, with value labels at the rings. The title, a subtitle or a scale title names what the radius measures; a unit alone does not.
- A good version shows: angular labels at regular steps in the unit of the angle, such as degrees, compass directions, hours or months. Clock, calendar and compass run clockwise from the top; any other angle runs as is usual in its field or, by default, counterclockwise from the right.
- A good version shows: a center at zero for counts, speeds and other amounts, unless they differ little for their size; otherwise a round value at or below the smallest, or a decibel floor that cuts off deep nulls; ring labels are evenly spaced. The data use most of the radius. Any fill is light and needs a zero center.
- A good version shows: the basic variant's angle and radius only, as points or a line and not as wedges: one color for all marks, or the optional category shown as groups or labels, and no reference or mean lines or rings, highlighted points, sectors or bands, callouts or annotations of extrema, or color scale.
- Expected, not a defect: marks that crowd near the center as long as each point or the line can be made out, a curve that dips into the center, links straight or bowed along the angle, a dense line without markers, an empty stretch or half circle, a plain rim that does not pass for one more ring, and a lopsided outline.
