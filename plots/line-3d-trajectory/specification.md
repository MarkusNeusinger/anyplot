# line-3d-trajectory: 3D Line Plot for Trajectory Visualization

## Description

A 3D line plot draws a path through space: points with three coordinates, joined by a line in the order in which they were recorded or computed. It shows where a movement or a mathematical curve climbs, turns back or circles a center, which a cloud of single points only hints at. On its own, a still picture does not show how far each point is from the viewer, so the viewing angle and faint reference lines around the path carry the depth; where the output is interactive, turning the view helps.

## Applications

- Following a flight path, a drone route or the track of an animal through air or water
- Showing the motion of a particle, a satellite or a robot arm over time
- Displaying the course of a borehole, a cave passage or a roller coaster
- Drawing mathematical curves such as knots, spirals and chaotic attractors

## Data

- `x` (numeric array) - first coordinate of each point, in path order
- `y` (numeric array) - second coordinate of each point
- `z` (numeric array) - third coordinate of each point, often the height
- `color` (numeric or categorical, optional) - time, another quantity such as speed, or the name of the path the point belongs to
- Size: about 100-2000 points per path, more where a curve would otherwise show corners
- Example: one path, or a few, recorded or computed over time, that use all three dimensions and whose turns the eye can follow

## Notes

- The line connects the points in their order and passes through each of them; a path with real corners keeps its corners
- The path reads in depth on the still picture; rotation and zoom are welcome where the library's output is interactive
- When x, y and z are known to be lengths in the same unit, the three axes share one scale, so that the path keeps its true shape; if a flat path needs one axis stretched, the chart says so, for example in the axis title
- A gradient of time helps most where the path returns to the same region; a gradient can also show another quantity, such as speed
- Several paths, each in its own color, can be compared in one chart
- A small named mark at the start and one at the end can show the direction of the path
- Where the path overlaps itself, a thinner line keeps the strands apart; a line colored by a gradient stays opaque, so that it matches its color bar

## What a good version looks like

- A good version shows: one continuous line per path through its points in their order, every point at its x, y and z values; a computed curve has enough points to read as smooth, and a recorded path keeps its real corners.
- A good version shows: the path from obliquely above, low or steep, so that its extent in every direction shows and its main loops lie apart as far as the shape allows. It is no mirror image: seen from above, the quarter turn from rising x to rising y is counter-clockwise, unless the field orders its axes otherwise.
- A good version shows: depth that reads on the still picture, because the path stands in a box, in front of walls or above a floor, all fainter than the line, or because a shadow, drop lines or the like place it in space. Where strands run close together, a thin line keeps them apart as far as the shape allows.
- A good version shows: three axes with tick values, each named by its quantity, with the unit where the data has one. Where the data has only names such as x, y and z, as in a mathematical curve or model, these stay. Neither an axis nor the color bar gets a unit that the data does not have.
- A good version shows: color with a meaning, if used. A gradient follows time or another quantity along the line and has a color bar that names it, with the unit if it has one; several paths each have their own color and a name, in a legend or beside the line.
- Expected, not a defect: a single path in one color; strands that still cross or cover each other in places once the angle lays the main loops apart, tight windings whose turns run together, and distant parts of the path that look smaller, or just as large in a view without perspective.
