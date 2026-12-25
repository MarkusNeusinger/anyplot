# scatter-3d: 3D Scatter Plot

## Description

A 3D scatter plot draws one point per observation at its x, y and z position. It is at its best where the three values are a place in space, or where three measured quantities form a pattern that no two of them show; to compare quantities two at a time, a scatter matrix or a 2D scatter plot with color is often easier to read. On its own, a still picture does not show how far each point is from the viewer, so the viewing angle, faint reference lines and cues such as a shadow on the floor carry the depth; where the output is interactive, turning the view helps.

## Applications

- Showing how measured positions fill a space, such as atoms, stars, earthquake foci or scan points
- Looking at three quantities measured on the same objects whose joint pattern no pair of them shows
- Checking whether known groups that overlap in a flat view come apart with a third measurement

## Data

- `x` (numeric) - first coordinate or quantity of each point
- `y` (numeric) - second coordinate or quantity of each point
- `z` (numeric) - third coordinate or quantity of each point, often the height
- `color` (numeric or categorical, optional) - a fourth quantity, or the name of the group the point belongs to
- Size: 50-500 points
- Example: positions in space, or three quantities measured on the same objects; the values could be real, singly and together, and the points form a structure that uses all three dimensions, such as a layer, a bent band or stretched groups, rather than round random clusters

## Notes

- The cloud reads in depth on the still picture; rotation and zoom are welcome where the library's output is interactive
- When x, y and z are known to be positions in space in the same unit, the three axes share one scale, so that the cloud keeps its true shape; if a flat cloud needs one axis stretched, the chart says so, for example in the axis title
- Positions in space are no mirror image: with z upward, the quarter turn from rising x to rising y is counter-clockwise from above, unless the field orders its axes otherwise
- Color adds most when it shows what the positions do not, such as a group or a fourth quantity; a gradient that repeats an axis can help too, for example to tell heights apart, and its key then has the same name as that axis
- If marker size varies, it means one thing: a quantity, with a key for the size, or nearness to the viewer, growing smoothly or in a few steps. Nearness needs no key, but where it could be taken for a quantity, a few words say what it is
- Where points crowd, smaller markers keep the inner ones visible, and points in one color, or in one color per group, can be lightly transparent; points colored by a gradient stay opaque, so that they match the color bar

## What a good version looks like

- A good version shows: one marker per observation at its x, y and z values, and three axes with several tick values each, named by their quantity, or x, y and z for positions in space, with the unit where the data has one. It is clear which axis a number belongs to, and all text stays readable beside lines and points.
- A good version shows: the cloud from obliquely above. One axis runs up the page, or down if it counts a depth, no axis is squeezed to a stub, and groups, if there are any, lie apart as far as the data allow.
- A good version shows: depth that reads without turning the view. The points stand in a box, before walls or above a floor; the grid is fainter than the points, and of two overlapping points the nearer lies on top. One more cue tells high from distant: a floor shadow, drop lines, smaller far points or a color for height.
- A good version shows: color and marker size with one meaning each, if they vary. A quantity has a key with its name, the unit if it has one, and values at least at both ends; size that only shows distance needs no key. Where color marks groups, each has its own color and its name in a legend or beside its points.
- Expected, not a defect: one color for all points, or one size while another cue shows the depth; near points that cover some far ones, groups that still overlap in places, axis lines stronger than the grid, tick labels at an angle to the page, far points that look smaller, and, in a still picture, one fixed viewpoint.
