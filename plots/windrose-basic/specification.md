# windrose-basic: Wind Rose Chart

## Description

A wind rose displays wind speed and direction data as a polar stacked histogram showing the frequency distribution of wind across compass directions. Each spoke represents a direction sector (typically 8-16 bins), with stacked colored segments indicating different wind speed ranges. This specialized meteorological visualization reveals dominant wind patterns, prevailing directions, and speed distributions simultaneously, making it essential for site assessment and environmental analysis.

## Applications

- Assessing wind farm site suitability by analyzing prevailing wind patterns and speed distributions
- Planning airport runway orientations based on historical wind direction frequencies
- Conducting air quality studies to understand pollutant dispersion patterns
- Designing building ventilation and urban planning based on local wind climatology

## Data

- `direction` (numeric) - Direction the wind blows from, in degrees clockwise from north (0/360 is north, 90 is east)
- `speed` (numeric) - Wind speed in consistent units (m/s, km/h, or knots)
- `frequency` (numeric, optional) - Pre-aggregated frequency counts per direction/speed bin
- Size: 500-50000 observations recommended for meaningful distributions
- Example: hourly wind measurements over one year with speeds that suit the place, at the majority of sites mainly light to moderate with strong winds rare, and a speed mix that differs by direction, the strongest winds coming mainly from one or two sides

## Notes

- Direction bins are typically 8, 12 or 16 equal sectors, each centered on its direction, so the north sector lies on both sides of 0 degrees
- Speed bins have simple limits, leave out no recorded speed (whole knots allow 1-3, 4-6, 7-10), usually end in an open top bin, and spread the common light and moderate winds over two or more bins, for example in 3 m/s steps at moderate sites and 5 m/s steps at very windy ones
- North is at the top and east to the right
- Ring labels show their unit, as a % sign or in a scale title; a scale title or one short line may also say that a spoke points to where the wind comes from, for example "Wind from each direction (% of observations)"
- Speed bins are ordered, so their colors are steps of one sequential ramp from the weakest to the strongest winds
- Observations recorded as calm, usually those with zero speed, have no direction: where they are more than a trace of the data, no spoke includes them and one short line on the chart gives their share, such as "Calm: 4%", so that spokes and calms together make up all observations
- Include a legend showing speed ranges and their colors
- Rings show a share of all observations, with calms counted in the total, or a number of observations

## What a good version looks like

- A good version shows: one spoke per direction sector, all sectors of the same angular width, with north at the top, as the Notes ask, the other directions following clockwise in compass order, and compass labels around the rim.
- A good version shows: each spoke's total length as the frequency of wind from that direction, read on round rings that count from zero, keep one scale in every direction and reach nearly as far as the longest spoke or farther, with percent or count labels off the colored spokes where their ring has free room.
- A good version shows: every spoke stacked into speed-bin segments in the same speed order, each segment's radial length the frequency of its bin, with bin ranges that are meaningful for the data, as the Notes ask.
- A good version shows: one color per speed bin, the same in every spoke, in ordered steps of one ramp from the weakest to the strongest winds, with neighboring steps that can be told apart, and a legend that gives every bin's speed range and names the unit.
- A good version shows: the basic variant's standard wind rose: besides the direction spokes, stacked speed bins, frequency rings, speed legend and the short text lines its spec asks for, no reference or mean lines or rings, highlighted sectors or spokes, callouts on the prevailing direction, or second rose.
- Expected, not a defect: a lopsided rose with long spokes at the prevailing directions and nearly empty sectors elsewhere, segments too thin to tell apart in rare directions and for the strongest speeds, and outer segments that cover more area than inner ones of the same frequency.
