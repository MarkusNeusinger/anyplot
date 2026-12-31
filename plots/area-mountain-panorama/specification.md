# area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks

## Description

A mountain panorama shows the horizon as one observer sees it: the outline of a real range against the sky, with its well-known summits named. The horizontal position is the compass bearing, and the vertical position is the angle above or below the observer's eye level, so a near ridge can stand higher in the picture than a taller summit far behind it. Filled ridge lines at several distances lie one behind the other and fade toward the sky, which gives the view its depth. The outlines come from an elevation model, so anyone who knows the range recognizes it. Unlike an elevation profile along a trail, the plot is the view from a single point.

## Applications

- Viewpoint boards and summit finders: which mountain is which from a terrace, a hut, or a cable car station
- Mountaineering and hiking: orienting by bearing and recognizing summits from a known place
- Geography and earth-science teaching: how distance and position change the way a range looks
- Travel guides, hiking magazines, and resort websites: a recognizable portrait of a famous range

## Data

- `bearing_deg` (numeric) - compass bearing of the sample in degrees, clockwise from north; it runs past 360 when the view crosses north
- `view_angle_deg` (numeric) - angle of the ridge line above (positive) or below (negative) the observer's eye level at that bearing
- `ridge` (integer) - distance layer of the sample, 1 for the nearest; the line of the farthest layer is the skyline
- `peak` (text) - the summit's name on the skyline sample at its top, empty on every other sample
- `elevation_m` (numeric) - the summit's official height in meters above sea level, given on the named samples only
- Size: 400-550 bearings per ridge line, 3-4 ridge lines, 7-13 named summits
- Example: the view from Gornergrat near Zermatt, with the Dufourspitze (4633 m), Liskamm (4532 m), Breithorn (4160 m), Matterhorn (4478 m), Dent Blanche (4357 m), Zinalrothorn (4221 m), and Weisshorn (4505 m)

## Notes

- Take a real, well-known range and compute its ridge lines from a free official elevation model, such as the one of swisstopo for Switzerland: at each bearing, the largest viewing angle up to a given distance. Don't invent, roughen, or smooth the outline
- Print the source the way its provider asks for, small and inside the picture, such as "Heights: © swisstopo", and name the viewpoint in the title or subtitle
- Draw the layers from far to near, each filled down to the lower edge; an optional sky gradient stays behind all of them
- Write each summit's usual local name with its height in meters below, and stagger the labels where summits stand close together
- A distant range spans only a few degrees: stretch the vertical scale until the skyline uses a good part of the plot height
- Prefer a wide landscape format; the horizontal axis can show degrees, compass points, or nothing

## What a good version looks like

- A good version shows: the true outline of a real range, taken from an elevation model and recognizable from the viewpoint that the title or subtitle names, with its broad shoulders, notches, and unnamed tops, never a row of invented triangles or smooth bumps.
- A good version shows: ridge lines at two to four distances, each filled down to the lower edge, the nearest one the strongest and the farther ones fading toward the sky, so that every layer stands out from the next and from the sky in both themes.
- A good version shows: every named summit at its own top on the skyline, with a thin leader line up to a label that gives the name and, below it, the height in meters, the labels staggered where summits are close and no leader line running through a name.
- A good version shows: heights in meters only in the labels, with no vertical axis in meters, because the vertical position is a viewing angle; bearings, where the horizontal axis shows them, turn clockwise from left to right.
- A good version shows: a skyline that uses a good part of the plot height, the best-known summit easy to find at first glance, for example through a bolder label, and the source of the heights in small print inside the picture, such as "Heights: © swisstopo".
- Expected, not a defect: a taller summit standing lower in the picture than a nearer one, a near ridge hiding part of the range, a strongly stretched vertical scale, no axis ticks or labels, and leader lines of different lengths.
