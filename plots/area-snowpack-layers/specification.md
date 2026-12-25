# area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type

## Description

For one place, the chart puts the date on the x-axis and the height above the ground on the y-axis. Each date is drawn as a stack of the snow layers lying there that day, colored by grain type, and the top of the stack is the snow height. Each snowfall adds a layer on top. Layers thin as the snow settles, are buried by later snowfalls and melt from the top in spring, so you can follow a single layer through the whole winter. Avalanche forecasters, snow researchers and ski area teams use the chart to see when a weak layer formed and how deep it is buried now.

## Applications

- Following a buried weak layer of surface hoar at an avalanche warning service, from the day it was buried until it lies deep in the snowpack
- Comparing a snowpack simulation with the snow pits that observers dig during the winter
- Judging in a ski area how fast the base settles and when it starts to melt
- Showing in a hydrology course how a snowpack builds up and turns into meltwater

## Data

- `date` (date) - the day of the snow profile, for example 2025-03-09
- `layer` (integer) - the number of the layer in order of formation. A layer keeps its number on every date, for example 7.
- `layer_bottom_cm` (numeric) - the height of the layer's lower edge above the ground in centimeters, for example 62
- `layer_top_cm` (numeric) - the height of the layer's upper edge above the ground in centimeters, for example 64
- `grain_type` (string) - the grain type of the layer on that date: one of new snow, rounded grains, faceted crystals, depth hoar, surface hoar and melt forms (5 or all 6 of them), for example surface hoar
- Size: 90 to 200 dates with snow, up to 20 layers on each date, one row per layer and date, about 900 to 2,500 rows
- A date without snow has no rows
- Example: an invented station, for example "Alp Tannrausch, 2,100 m", through one winter from early November to late May, with profiles every day or every second day. The subject is always snow; the place, the climate and the winter may vary, and the altitude, the snow depth and the date the ground is bare again fit each other and the region.

## Notes

- Generate the data from a small snowpack model rather than drawing the edges by hand. Each layer has a mass per area from its snowfall and a density that rises as it settles. Its thickness is the mass divided by the density, and the layers are stacked from the ground in the order they formed. Fresh snow settles fastest and old layers slowly. As a guide, snow has about 50 to 150 kg/m³ on the day it falls, old dry snow 200 to 450, depth hoar often only 200 to 350, and wet spring snow up to 550.
- On every date the layers fill the height from the ground to the snow surface with no gaps and no overlaps. The upper edge of the highest layer is the snow height and is drawn as a clear outline in the neutral ink color on the top edge of the stack.
- The same layer on neighboring dates forms one continuous band with no seams between the dates. Layers never change their order, and a new layer only starts on top of the stack.
- On its first date a layer starts with a vertical edge at its full thickness and does not taper in from the day before; the snow height outline rises along that edge too. After that, its edges may run in daily steps or as straight lines from date to date. A layer that melts away may end with a vertical edge on its last date or thin to nothing by the next one. All of these are correct, but one chart uses one style throughout.
- After it has formed, a layer never gets thicker. The snow height jumps up with a snowfall, sinks slowly while the snow settles, and falls fast in the spring melt, which removes layers from the top. Only layers that meltwater or rain has reached turn into melt forms; the dry layers below them keep settling slowly, with no sudden loss of thickness.
- At least one layer of surface hoar, about 1 to 2 cm thick when it is buried, forms on the surface, is buried by the next snowfall and stays visible as a thin band that sinks toward the ground over the following weeks, until meltwater turns it into melt forms. It is drawn at its true thickness, not widened. A text label names the layer and gives the date of the snowfall that buried it, for example "Surface hoar, buried" followed by that date, and a thin leader line runs from the label to the band, ending on the band itself.
- Every snowfall that clearly raises the snow height starts as new snow, also in spring. A layer can change its grain type later, for example from new snow to rounded grains after some days, to faceted crystals after several cold days, or to melt forms when it gets wet. The band then changes color on that date and keeps its place in the stack.
- Neighboring layers of the same grain type may run together in one color. Thin lines between layers are allowed if they are page-colored or faint enough that the stack's colors stay clear.
- Colors follow the international convention (appendix A.2 of the classification cited below) as closely as the Imprint palette allows:
  - New snow takes brand green.
  - Faceted crystals take cyan for the convention's light blue.
  - Depth hoar takes blue.
  - Melt forms take matte red. Here red names a grain type, not danger.
  - Surface hoar is chosen first and takes lavender or rose, whichever stands out more from the layers around it.
  - Rounded grains, pink by convention, would then look too much like surface hoar, so they take ochre and never the other purple.
- The convention is not designed for color-blind readers, which is why the label on the surface hoar band matters.
- The legend names the grain types in words. The two-letter codes (PP, RG, FC, DH, SH, MF) may stand beside the words but never replace them.
- The height axis starts at 0 at the ground and is labeled in centimeters. The date axis covers the whole winter and marks the first day of each month with a tick, a grid line or the month's name; no tick or grid line stands in the middle of a month. Dates without snow at the start and end of the winter stay on the axis as empty space.
- The title names the station and the winter.
- Check values: leaving wind and evaporation aside, a layer keeps its mass until it melts, and its mass per area is its thickness in meters times its density. A layer of 30 cm at 100 kg/m³ holds 30 kg/m², which equals 30 mm of water. Once it has settled to 300 kg/m³, it is 10 cm thick. ([International Classification for Seasonal Snow on the Ground, section 2.5](https://cryosphericsciences.org/wp-content/uploads/2019/02/snowclass_2009-11-23-tagged-highres.pdf))
- Differs from the existing `area-stacked` and `area-cumulative-flow` specs, where the same series run through the whole chart, and from `column-stratigraphic`, which shows the layers of one place at one time.
- Reference: [NHESS 20, 1557, 2020, figure 3 (a, c, e)](https://nhess.copernicus.org/articles/20/1557/2020/), which draws simulated layer heights and grain types through part of a winter and notes that the conventional fuchsia for surface hoar has little contrast with the layers around it.

## What a good version looks like

- A good version shows: every date's layers stacked from 0 cm to the snow surface without gaps or overlaps, each layer one continuous band colored by grain type, and the snow height as a neutral-ink outline on the top edge of the stack.
- A good version shows: the snow height jumping with each snowfall, sinking slowly as the snow settles and falling fast in the spring melt, while every band keeps its order and never thickens after its first date.
- A good version shows: a thin surface hoar band at its true thickness in a purple that stands out from its neighbors, followed from burial toward the ground, with a label whose leader line ends on the band.
- A good version shows: the grain-type colors mapped as the Notes ask, a legend naming every grain type in words, a height axis in centimeters from 0, and a date axis spanning the whole winter.
- Expected, not a defect: vertical edges where a snowfall starts or a melted layer ends, steps or kinks in band edges, a surface hoar band in separate steps where the snow below sinks fast, bands changing color on one date, neighbors of one grain type merging, and empty space before the first snow and after the melt.
- A good version shows: where a layer changes its grain type, the band changing color on that date without a gap or seam and keeping its place in the stack.
