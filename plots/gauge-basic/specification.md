# gauge-basic: Basic Gauge Chart

## Description

A gauge chart (also known as a speedometer chart) displays a single value within a defined range using a semi-circular or circular dial. It suits one current reading whose place between known limits matters more than its exact size, such as a measurement in its safe range or progress toward a goal: a glance shows whether the value is acceptable. It takes a lot of space for a single number and shows no history; for several measures side by side, a bullet chart is more compact.

## Applications

- Showing whether an equipment or vehicle reading lies in its safe operating range
- Showing CPU or memory utilization percentage in system monitoring tools
- Displaying a company's quarterly revenue against its quarterly target in executive dashboards
- Indicating completion percentage for project milestones or fundraising goals

## Data

- `value` (numeric) - The current value to display on the gauge; its column is named after the measure, with the unit where it has one
- `min_value` (numeric) - The minimum value of the gauge range (default where the usual range is unknown: 0, or a round number below the value and the lowest threshold if either is negative)
- `max_value` (numeric) - The maximum value of the gauge range (default where the usual range is unknown: 100 for a percentage, otherwise a round number above the value and the highest threshold)
- `threshold_1` through `threshold_n` (numeric, optional) - the boundaries of the color zones, ascending, one column per boundary (two boundaries create three zones)
- Size: Single value display
- Example: one current reading of one measure in its usual unit, with the scale ends and, where the measure has them, the limits that are usual for it; with limits, the reading lies clearly inside a zone, not right at one of them

## Notes

- Use a semi-circular gauge for dashboard widgets where vertical space is limited
- Values increase clockwise, as on a speedometer: the minimum at the left end of the arc, the maximum at the right end
- Color each zone by what it means: green for the range where the reading should be, wherever on the scale that lies, amber for caution, red for bad. Where the measure has no good or bad range, all zones take ordered steps of one ramp, none in the green or red of a judgment. Neighboring zones differ
- Without thresholds the track of the dial is one neutral color, neither red nor green; a value arc drawn on it may be green
- Threshold numbers at the zone boundaries, zone names on the dial, or a short key with each zone's range tell the zones apart without color too; the needle hides none of them
- Display the current value prominently as a label, typically centered below the gauge, where the needle crosses it at no reading
- The picture names the measure and gives its unit, where it has one, beside the value or in the name
- The needle or arc indicator should clearly point to the current value position
- The scale spans the usual range of the measure and need not start at 0 or end at 100; where the value lies beyond an end, the needle or arc stops at that end and the label gives the true value

## What a good version looks like

- A good version shows: one semi-circular or circular dial whose arc runs clockwise from the minimum at its left end to the maximum at its right end, as the Notes ask, the values spread evenly along it and the two ends labeled.
- A good version shows: a needle that points to, or a value arc that ends at, the position of the current value on that scale, as the Notes ask, visible against the dial in both themes.
- A good version shows: color zones, where thresholds are given, that change exactly at the threshold values: green for the good range wherever it lies, amber for caution, red for bad, or ordered steps where the measure has no good or bad range. Neighbors differ, and numbers or names, not only color, tell zones apart.
- A good version shows: the current value as a prominent number, typically centered below the gauge, readable in both themes, not crossed by the needle and agreeing with where the needle or arc points; the picture names the measure, and the unit, if it has one, stands beside the value or in that name.
- A good version shows: the basic variant's single value on one dial: besides the needle or value arc, the scale, the value label, the measure's name and unit, and the zones with their names, numbers or key, no second needle or value, target, reference or mean lines or markers, highlighted zone, callouts, or extra panel.
- Expected, not a defect: zones of unequal width where the thresholds are unevenly placed, a green zone at the low end or in the middle of the scale, a needle resting near one end or stopped there by a value beyond it, a large unfilled part of the arc, and a dial too coarse to read the exact value, which the label gives.
