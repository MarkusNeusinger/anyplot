# ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles

## Description

A ridge map draws terrain with lines only. Each row of an elevation grid is one west-to-east profile, placed on the page at its north-to-south position and raised by its elevation, so mountains appear as overlapping ridges. Each profile is filled down to its baseline with the page color, so a nearer ridge hides the terrain behind it, as in the Joy Division "Unknown Pleasures" style. Hikers, cartographers and poster makers use it to show a landscape without colors, contour lines or shading.

## Applications

- Designing a poster of a mountain range, a national park or an island
- Showing relief in a hiking guide or an exhibition
- Teaching how parallel terrain profiles add up to a landscape

## Data

- `x_km` (numeric) - the distance east of the southwest corner in km, for example 12.5
- `y_km` (numeric) - the distance north of the southwest corner in km, the same for all points of one profile, for example 8.0
- `elevation_m` (numeric) - the height above sea level in m, for example 1240; missing at sea
- Size: 40 to 100 profiles with 150 to 400 points each
- Example: an invented mountainous island computed in the code with a fixed random seed, its relief connected (for example summits joined by crests, or valleys running down to the coast) and its forms carrying over from one profile to the next, with sea between the land and the edge of the data on every side, and one natural lake that nearer ridges leave in view

## Notes

- Use an invented landscape computed in the code, with no download, and state on the chart in a few words that the landscape is invented
- The baseline of each profile (elevation 0) sits at its `y_km` on the page, and all profiles share one height scale
- Draw the profiles from north to south, and fill each one from its line down to its baseline with the page color, so a nearer (more southern) ridge hides what lies behind it
- State the vertical exaggeration on the chart: the page length of 1 km of height divided by the page length of 1 km from west to east
- The line breaks at the coast where elevation is missing, and a natural lake fills a hollow: a flat stretch of constant elevation with its shore level with the water or higher
- No axes, ticks or gridlines; a title, the invented-landscape note and the exaggeration note are the only text
- Differs from `ridgeline-basic`, where each ridge is the estimated density of a group, and from `area-elevation-profile`, which draws a single section; here many parallel sections form a map

## What a good version looks like

- A good version shows: many evenly spaced west-to-east profiles in one line color, each rising from its own baseline at its north-south position, with mountains reading as overlapping ridges, and lines thin enough that crowded slopes mostly read as separate lines and not as a solid band.
- A good version shows: each profile filled with the page color down to its baseline, so a nearer southern ridge hides the lines behind it instead of crossing them.
- Expected, not a defect: northern slopes and whole valleys hidden behind taller ridges in front, and profiles that stop and restart at the coast.
- A good version shows: where a profile reaches the sea, its line ending at the coast with no line drawn over the water, and a lake as a flat straight stretch in a hollow: as far as the shore is in view, the line leaves the water level or upward on both sides, not downward.
- A good version shows: no axes, ticks or gridlines, and short on-chart text that names the landscape as invented and states the vertical exaggeration.
- A good version shows: one height scale for all profiles, strong enough that mountains stand out in front of the land behind them and hide some of it, and moderate enough that most of the land stays in view.
