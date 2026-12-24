# map-street-network: City Street Network Map by Road Class

## Description

A street network map draws every street of a district as a line, with the line width set by road class, and adds water and parks as flat shapes. It leaves out map tiles, buildings and street names, so the pattern of the streets becomes the subject: grids, irregular old centers, ring roads and radial main roads become visible at a glance. Urban planners, designers and makers of map posters use it to show and compare the form of a city, in the spirit of figure-ground street network diagrams of a square mile of a city.

## Applications

- Comparing the street patterns of districts at the same scale in urban planning
- Teaching how grids, ring roads and old centers differ in street layout and density
- Designing a map poster or a book cover from a city's street pattern

## Data

- `feature_id` (integer) - one street or one area, for example 1042; all rows of a feature share it
- `vertex_order` (integer) - the position of the vertex along its street or around its area outline, for example 3
- `x_m` (numeric) - the east position of the vertex in meters on a flat local grid, for example 1240
- `y_m` (numeric) - the north position of the vertex in meters on the same grid, for example 865
- `feature_class` (categorical) - a road class (primary, secondary, tertiary, residential) for a street, or an area class (water, park) for an area
- Size: 300 to 1,500 streets with 2 to 40 vertices each, and 2 to 5 areas
- Example: an invented city generated in the code with a fixed random seed, about 3 km by 3 km, with a rectangular grid quarter, an irregular old center inside a ring road, radial main roads leaving the center, a river with a few bridges, and two or three parks

## Notes

- Draw an invented city, generated in the code with a fixed random seed, and say on the map that it is invented, for example in the title or a small caption; do not download map data, and if the map prints a town name, invent that too instead of using the name of a known town
- Mix street patterns: for example a rectangular grid quarter, an irregular old center with short, bent streets and small blocks, a ring road around it and radial main roads leaving it
- Both directions have the same scale (equal aspect), so blocks are not stretched, and a scale bar shows the distance in meters or kilometers
- Line width grows with road class, from thin residential streets to wide primary roads, and higher road classes are drawn on top of lower ones
- Streets that meet join without a visible gap, for example by sharing a vertex where one ends on another; only a few roads, mostly main roads, cross the water, as bridges
- The streets form one connected network: each quarter, the old center included, runs into what lies next to it by several streets instead of hanging on one through road; across the water the few bridges are enough
- A street ends on another street, at a park, a square, a river bank or the edge of the map, or as a short dead end, but not in the water
- Water and parks are filled shapes below the streets, in quiet colors that keep the streets the subject
- Axes, ticks and grid lines are hidden, and the key and the scale bar cover no street
- A small legend or key names the road classes by line width, each sample about as thick as that class on the map, and the area classes by color
- Streets share one color that stands apart from the water and the parks, because road class is shown by width
- Street ends and bends look continuous, for example with round line caps and joins where the library offers them
- Differs from `map-tile-background`, which places data points on downloaded map tiles, and from `map-route-path`, which draws one route over a basemap; here the streets themselves are the data, and there are no tiles, points or street names
- Reference: [Square-mile street network visualization](https://geoffboeing.com/2017/01/square-mile-street-network-visualization/), which compares city street patterns as figure-ground diagrams at the same scale

## What a good version looks like

- A good version shows: the streets of the invented city as lines at equal scale in both directions, with a scale bar and a note on the map that the city is invented.
- A good version shows: distinct street patterns side by side, such as a rectangular grid, an irregular old center with small blocks that does not look clearly emptier than the quarters around it, a ring road and radial main roads, all joined into one network.
- A good version shows: line width that grows with road class, with primary roads wider than residential streets and drawn on top of them.
- A good version shows: water and parks as quiet filled shapes beneath the streets, with only a few roads, mostly main roads, crossing the water as bridges, and a small key naming the road and area classes.
- Expected, not a defect: no axes, ticks, tiles, buildings or street names, loose street pieces cut off by the edge of the map, and dense areas where many thin residential streets merge into a dense texture.
- A good version shows: where many thin streets crowd together, the main roads still stand out by width and the crossings stay joined without gaps.
