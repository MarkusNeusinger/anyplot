# choropleth-basic: Choropleth Map with Regional Coloring

## Description

A choropleth map shades geographic regions, such as countries, states or counties, by a value measured for each of them. It shows at a glance where values are high or low and whether neighbors resemble each other. The color stands for the value, but a large region catches the eye more than a small one, whatever its value. Regions that should count equally are better drawn as equal tiles, and totals as sized symbols on a map.

## Applications

- Displaying population density or demographic statistics across countries or states
- Comparing energy use, land cover or access to services between regions
- Showing economic indicators like GDP per capita or unemployment rates by geographic area
- Mapping disease prevalence or health outcomes across administrative regions

## Data

- `region_id` (string) - geographic identifier (country ISO code, state FIPS code or region name)
- `value` (numeric) - a rate, density or share per region (e.g., population density, unemployment rate, percentage); not a raw total
- Size: 10-200 regions; counties can run into the thousands
- Example: country-level population density, or a US state-level rate. A real region carries its real published value, rounded if need be, for the year or span that the title or the legend names, from an openly usable source named in the code; random or guessed numbers never stand on real places

## Notes

- Include a color legend that names the measure and its unit and labels enough values or class bounds to read any color back
- Use a map projection suited to the mapped extent, best an equal-area one (e.g., Equal Earth for the world, Albers for the US); a compromise such as Robinson is fine for the world, but Mercator or plain longitude and latitude enlarge the regions far from the equator
- Use a sequential color scale, or a diverging one around a meaningful center; where a few extreme values would leave most regions in nearly one shade, use a logarithmic scale or about three to seven classes whose bounds follow the data
- Ensure region boundaries are clearly visible but not overwhelming
- If a region of the mapped area has no value, keep it on the map in gray or a hatched pattern and say what that style means, for example with a "No data" entry in the legend

## What a good version looks like

- A good version shows: every region as a filled area with its real outline, simplified but recognizable, in a projection suited to the mapped extent, as the Notes ask, and shaded by its own value, a real one where the place is real. Equal tiles, invented shapes or symbols instead of outlines are another map type.
- A good version shows: a color scale that fits the data (sequential, running from light to dark with the values, or diverging around a meaningful center) and tells most regions apart even where a few values are extreme, with a color legend, as the Notes ask: a color bar or class swatches with their bounds.
- A good version shows: region boundaries clearly visible but thinner and quieter than the fills, as the Notes ask, so neighbors of similar shade stay separate in both themes.
- A good version shows: regions that lack a value, if any, still drawn, in gray or a hatched pattern that is explained, as the Notes ask, and set off from every color of the scale and from the background, so they read neither as a low value nor as water.
- A good version shows: the basic variant's single shaded layer: besides the boundaries, color legend and no-data style the Notes ask for, plain region name labels and an inset map for a far-off part, no proportional symbols or point overlays, reference lines, highlighted regions, callouts or other insets.
- Expected, not a defect: large regions dominating the picture while small ones are hard to make out, shapes and sizes distorted by the projection away from its center, and neighboring regions with very different shades.
