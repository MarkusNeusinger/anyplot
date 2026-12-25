# line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)

## Description

A spacetime diagram, or Minkowski diagram, puts position on the horizontal axis and time on the vertical axis, both in units in which light always runs at 45 degrees. The light cone of the event at the origin bounds what this event can influence (its future) and what can have influenced it (its past). A second, tilted pair of axes shows the position and time that a moving observer gives to the same events. Physics teachers, students and science writers use it to explain simultaneity, time dilation and causality without long calculations.

## Applications

- Showing that two flashes that happen at the same time for one observer happen one after the other for a moving one
- Following a traveler who flies to a star and back and ages less than the people at home
- Explaining how short-lived particles created in the upper atmosphere reach the ground
- Checking whether a signal from one event could have caused another

## Data

- `object` (string) - the name of an event or of a moving object, for example Spaceship or Flash A
- `kind` (string) - `event` for a single point, `worldline` for one point of a moving object's path
- `step` (integer) - the order of the points along a worldline from early to late; 1 for an event
- `x` (numeric) - position, for example 3.0 (light-years)
- `ct` (numeric) - time multiplied by the speed of light, in the same unit as `x`, for example 5.0 (light-years)
- Size: 2 to 4 events and 1 to 3 worldlines with 2 to 100 points each
- The speed of the moving observer is one constant β = v/c between 0 and 1, large enough for a clearly visible tilt, for example 0.6; the light lines, the tilted axes and the coordinates x′ and ct′ are computed from it and are not columns
- Example: β = 0.6; Earth at rest at x = 0, a star at rest at x = 6 light-years, the Spaceship leaving Earth at the origin at 0.6 c, two flashes that have the same ct′ but different ct, and a third event with another ct′

## Notes

- Both axes have the same unit and the same scale, on a square plot area, so light lines run at 45 degrees on the page; the square canvas fits this best. The axis titles name quantity and unit, for example Position x (light-years) and Time ct (light-years)
- The origin lies inside the plot, with room to the left, to the right and below it, so that the past is visible too
- Two light lines, x = ct and x = −ct, cross at the origin and run to the edges of the plot. The future (above, between them) and the past (below, between them) are lightly filled in one neutral tint, the same for both; the elsewhere regions (left and right) stay unfilled. Future, past and elsewhere are each labeled inside their region; elsewhere may be labeled on one side or on both
- The light lines take a color or line style of their own, different from both the upright axes and the moving observer's color, and are named once, beside one of the lines or in a legend
- A worldline is one connected line through its points in `step` order; it never runs downward and is steeper than 45 degrees in every segment, because no object with mass reaches the speed of light. An object at rest is a vertical line. A light signal, if drawn, runs at exactly 45 degrees
- The moving observer moves in the positive x direction. Both tilted axes pass through the origin and lean toward the light line x = ct by the same angle, whose tangent is β: the ct′ axis is the line x = β·ct and the x′ axis is the line ct = β·x. They are drawn through the origin across the plot and named x′ and ct′ at their positive ends, and the speed is written on the plot, for example v = 0.6c
- The moving observer passes through the origin, so the ct′ axis is also this observer's worldline. A worldline that runs along an axis, tilted or upright, is drawn on top of that axis and thicker than it; on the ct′ axis it takes the color of the tilted axes
- The upright axes x and ct are drawn through the origin in the neutral color of the text. The tilted axes, their names, their tick labels, the speed label, all lines parallel to them and, if wanted, the primed coordinates in a label share the first Imprint color (brand green), which no other element uses, so color tells the two observers apart. Other worldlines and the events take other Imprint colors, or the neutral ink, and are named by direct labels or a legend; where such a color is hard to read as text, the name of that worldline or event can stand in the neutral ink beside it
- Labels are easy to read and leave the lines whole: no light line, axis, worldline, simultaneity line or dashed line runs through a name, a number or a coordinate, and no label or its box hides a stretch of such a line. A tick number close to a line and a narrow halo that only nicks one are fine. Where an event has no free space beside it, its label can stand farther away with a thin solid leader line in the neutral ink, or the event takes a letter and its name and coordinates go into a key in an empty corner
- For at least one event off all four axes, two dashed lines in the tilted-axes color lead from the event to the tilted axes and end exactly on them: one parallel to the x′ axis ends on the ct′ axis at the event's ct′, one parallel to the ct′ axis ends on the x′ axis at the event's x′. An event that shares its ct′ with no other event suits this best; where the dashed line to the ct′ axis falls on the line through simultaneous events, its dashes still show, for example on a paler line. Dashed lines from the event to the upright axes, if drawn, are in the neutral color. The event's label, or its entry in the key, states its coordinates for both observers, for example (x, ct) = (2, 4) and, at β = 0.6, (x′, ct′) = (−0.5, 3.5)
- x′ = γ(x − β·ct) and ct′ = γ(ct − β·x) with γ = 1/√(1 − β²); every primed number on the plot is computed this way, never typed in
- Tick marks on the tilted axes, if drawn, stand farther apart than the same step on the upright ones, by the factor √((1 + β²)/(1 − β²)), so that one unit of x′ or ct′ is that much longer on the page than one unit of x or ct. Where all four axes carry numbers, the same step is best, for example every 2 light-years. A finer step on the tilted axes, such as every 1 beside every 2 at β = 0.6, makes the longer unit look shorter; a coarser one, or unlabeled ticks between the numbers, is fine
- Events that are simultaneous for the moving observer lie on one line parallel to the x′ axis; where the data has such events, that line is drawn in the tilted-axes color. Simultaneous means that they share one ct′, not that their light reaches the observer at the same moment, so a label on this line, if there is one, says simultaneous or same ct′, not that the observer sees them at the same time
- An event happens at one place and one time, so its name fits a moment, for example Flash A, Probe launched or Radio signal sent; the bare name of a thing that goes on existing, such as a buoy, reads like a worldline
- Real places keep their real distances, for example 8.3 light-minutes from the Sun to Earth, and an event fits its surroundings: a meteor or a lightning strike needs an atmosphere and does not happen in empty space. Invented stars, stations and ships are free. A particle or an invented spaceship can move at any speed below that of light; an everyday or existing vehicle moves at a large fraction of it only where the title or subtitle calls the scene a thought experiment
- Where the page answers a hover, an event shows its name and its coordinates for both observers, never a bare number, and helper lines such as the axes, the light lines and the dashed lines stay silent or give their name. If a click on a legend entry hides something, it hides everything that the entry names, for example both light lines
- Check values: at β = 0.5 the tilted axes lean by 26.6 degrees and one unit on them is 1.29 times as long as on the upright axes ([source](https://en.wikipedia.org/wiki/Spacetime_diagram)); at β = 0.8 the event at x = 4 and ct = 5 light-years has x′ = 0 and ct′ = 3 light-years ([source](https://en.wikipedia.org/wiki/Twin_paradox))
- No existing spec lays a second, tilted pair of axes over the first. `line-marey-timetable` also draws movement over time and distance, but for one observer and without light lines; `phase-diagram` plots a variable against its rate of change, and `scatter-complex-plane` shows points on one pair of axes
- Reference: https://en.wikipedia.org/wiki/Spacetime_diagram

## What a good version looks like

- A good version shows: equal scales on a square plot area with the origin inside it, two light lines crossing at the origin at 45 degrees on the page and reaching the plot edges, the future and past lightly filled in one neutral tint, and future, past and elsewhere each labeled.
- A good version shows: the tilted x′ and ct′ axes through the origin, both leaning toward the light line x = ct by the angle whose tangent is β, named at their ends in the one color they share with every line parallel to them and with the speed label, while the upright axes stay in the neutral ink.
- A good version shows: every worldline steeper than 45 degrees and never running downward, any object at rest as a vertical line, any worldline along an axis drawn on top of it and thicker, and any numbers on the tilted axes standing visibly farther apart than those on the upright ones, never at a finer step.
- A good version shows: for at least one event off the axes, two dashed lines parallel to the tilted axes that end exactly on them at its computed x′ and ct′, its coordinates for both observers in a label or a key, and one line parallel to the x′ axis through any events that are simultaneous for the moving observer.
- A good version shows: every name, tick number and coordinate standing beside the light lines, axes, worldlines, simultaneity line and dashed lines, not on them, and each of these lines whole, with no stretch hidden by a label.
- Expected, not a defect: an asymmetric plot whose tilted axes crowd toward one light line, empty elsewhere regions, upright and tilted coordinates of one event that differ, dashed lines that cross a worldline or a light line, and a tick number close to a line or a narrow halo that nicks one.
