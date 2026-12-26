# heatmap-geographic: Geographic Heatmap for Spatial Density

## Description

A geographic heatmap visualizes spatial density or intensity values across a map using continuous color gradients. Unlike choropleth maps that color discrete regions, this plot shows smooth density variations computed from point data or gridded values. The color intensity at each location represents the concentration or magnitude of the underlying data, making it ideal for identifying hotspots, clusters, and spatial patterns in geographic data.

## Applications

- Visualizing crime incident density across a city to identify high-risk areas
- Mapping population or activity density in urban planning studies
- Displaying temperature, pollution, or environmental measurements interpolated across a geographic region
- Showing customer or event density for retail site selection and marketing analysis

## Data

- `latitude` (numeric) - Geographic latitude coordinate (-90 to 90)
- `longitude` (numeric) - Geographic longitude coordinate (-180 to 180)
- `value` (numeric, optional) - Weight of each point, such as a count (defaults to 1 for pure density), or a measurement at the point, such as a temperature; a measurement is averaged locally, not summed, so that many points close together don't look like a high value
- Size: 100-10,000 points (density estimation works best with sufficient data coverage)
- Example: GPS coordinates of events, sensor locations with measurement values, or activity locations, each point where its subject can be (a sensor on land, a ship on water)

## Notes

- Use kernel density estimation (KDE) or similar interpolation to create the continuous heatmap layer
- Apply a sequential colormap with transparency to allow the basemap to show through; ideally the opacity rises from zero with the density, so that empty places stay clear and the layer fades out without a hard edge
- Include a colorbar legend showing the density or intensity scale; a density doesn't carry the name or unit of the raw measurement
- Add geographic context with country boundaries, coastlines, or street maps as a basemap, in a projection or aspect ratio that draws equal distances about equally long in both directions
- Consider adjusting the bandwidth/radius parameter based on data density and geographic scale
- For interactive libraries, enable zoom to explore density at different scales

## What a good version looks like

- A good version shows: a smooth, continuous density or intensity layer whose hot spots lie where the points concentrate on the map, reading as gradual color transitions rather than as separate dots or bounded regions.
- A good version shows: a sequential colormap rising with density, applied with transparency, as the Notes ask, so the basemap stays readable beneath the layer around and between the hot spots.
- A good version shows: a color bar legend, as the Notes ask, that shows the density or intensity scale and says what it measures; a relative scale from sparse to dense is acceptable for pure density.
- A good version shows: a basemap of country boundaries, coastlines or streets, as the Notes ask, that locates each hot spot.
- A good version shows: smoothing matched to the data density and geographic scale, as the Notes suggest: separate hot spots stay separate, yet the layer does not break up into one blob per point.
- Expected, not a defect: soft edges that spread past the outermost points, also over water or across borders where nothing was recorded, individual points no longer visible, and large parts of the map with no color.
