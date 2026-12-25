# choropleth-basic: Choropleth Map with Regional Coloring

## Description

A choropleth map shades geographic regions, such as countries, states or counties, by a value measured for each of them. It shows at a glance where values are high or low and whether neighbors resemble each other. The color stands for the value, but a large region catches the eye more than a small one, whatever its value. Where every region should count equally, a tile grid map serves better, and totals belong on a map with sized symbols.

## Applications

- Displaying population density or demographic statistics across countries or states
- Comparing energy use, land cover or access to services between regions
- Showing economic indicators like GDP per capita or unemployment rates by geographic area
- Mapping disease prevalence or health outcomes across administrative regions

## Data

- `region_id` (string) - geographic identifier (country ISO code, state FIPS code or region name)
- `value` (numeric) - a rate, density or share per region (e.g., population density, unemployment rate, percentage); not a raw total
- Size: 10-200 regions; a map of counties can run into the thousands
- Example: country-level population density, or a US state-level rate
- Constraint: a real region carries its real published value, rounded if need be, from an openly usable source named in the code, all regions for the same year or span; random or guessed numbers never stand on real places, and a real region stays without a value only where the source has none

## Notes

- Include a color legend that names the measure and its unit and labels enough values or class bounds that a value can be read off any color; where the data belongs to a year or span, the legend or the title names it
- Use a projection suited to the mapped extent, best an equal-area one (e.g., Equal Earth for the world, Albers for the US); Robinson or a conformal conic is fine too, but across a continent or the world Mercator or plain longitude and latitude enlarges the regions far from the equator
- Use a sequential color scale, or a diverging one around a meaningful center; where a few extreme values would leave most regions in nearly one shade, spread the regions with a logarithmic scale, an open-ended last step (e.g., "20 or more") or about three to seven classes with unequal steps
- Ensure region boundaries are clearly visible but not overwhelming
- If a region of the mapped area has no value, keep it on the map in gray or a hatched pattern and say what that style means, for example with a "No data" entry in the legend

## What a good version looks like

- A good version shows: every region as a filled area with its own outline and value, in a projection suited to the mapped extent, as the Notes ask. A real place has its real outline, simplified but recognizable, and its published value, not a made-up one. Equal tiles or symbols instead make a related but different map.
- A good version shows: a color scale that fits the data, sequential from light to dark with the values or diverging around a meaningful center, on which a few extreme values don't push most regions into nearly one shade, with a color legend, as the Notes ask: a color bar or class swatches with their bounds.
- A good version shows: region boundaries clearly visible but thinner and quieter than the fills, as the Notes ask, so neighbors of similar shade stay separate in both themes.
- A good version shows: regions that lack a value in the source, if any, still drawn, in gray or a hatched pattern that is explained, as the Notes ask, and set off from every color of the scale and from the background, so they read neither as a low value nor as water.
- A good version shows: the basic variant's single shaded layer with the boundaries, the color legend and any no-data style. Plain region names and insets for far-off parts, such as Alaska, may join it, but no proportional symbols or point overlays, reference lines, highlighted regions, callouts or other insets.
- Expected, not a defect: large regions dominating the picture while small ones are hard to make out, the distortion that a projection the Notes accept leaves toward the edges of the map, neighboring regions with very different shades, and a world map without Antarctica.
