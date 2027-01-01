# map-tile-background: Map with Tile Background

## Description

A map visualization that displays data points on top of a tile-based background, such as a topographic street map or satellite imagery. Unlike vector-based basemaps, tile backgrounds provide rich geographic context including street-level detail, terrain, or satellite imagery that loads dynamically as the user navigates. This visualization is essential for location-based analysis where real-world geographic context enhances data interpretation.

## Applications

- Visualizing location-based business data (store locations, service areas) with street-level context
- Plotting GPS tracks or routes on real maps for navigation and transportation analysis
- Displaying sensor or IoT device locations with surrounding terrain and infrastructure
- Analyzing urban vs rural patterns with satellite imagery providing land use context

## Data

- `lat` (numeric) - Latitude coordinate for each point (-90 to 90)
- `lon` (numeric) - Longitude coordinate for each point (-180 to 180)
- `value` (numeric, optional) - Data value for color or size encoding
- `label` (string, optional) - Text label or identifier for each point
- Size: 10-500 points (tile maps work well with moderate point density)
- Example: City landmarks with their published height, opening year or visitor numbers, or measuring stations with their published values

## Notes

- Take the tiles from a free government source that needs no key: USGS The National Map (topographic map or aerial imagery, street detail in the US), swisstopo (national map of Switzerland, street detail) or NASA GIBS (satellite view, worldwide, up to zoom 8)
- Do not use OpenStreetMap, CARTO, Esri, or Stamen tiles: their terms bar automated rendering or ask for a key or an account
- Where the library's runtime can't load tiles, as in JavaScript, real outlines take their place: land, water and borders from Natural Earth or the US Census Bureau, for an area whose shapes they show in enough detail; no made-up streets and no tile pattern drawn in code
- Choose example data the source covers in enough detail; a street-level example lies in the US or in Switzerland
- Set appropriate initial zoom level based on data extent (auto-fit to data bounds)
- Layer data markers on top of the basemap with sufficient contrast and optional outline
- Credit the source of the basemap on the map ("Basemap: USGS The National Map", "Basemap: © swisstopo", "Imagery: NASA GIBS", "Outlines: Natural Earth" or "Outlines: US Census Bureau")
- For interactive libraries, enable zoom and pan to explore data at different scales
- Consider marker clustering for dense point distributions at low zoom levels

## What a good version looks like

- A good version shows: a tile background (street, terrain or satellite imagery from a tile provider) covering the whole map area without missing or misaligned tiles, or, where the library's runtime can't load tiles, real outlines of land, water and borders as the Notes ask, giving the type's real-world context.
- A good version shows: data markers layered on top of the tiles or outlines, each at its latitude and longitude apart from the clustering of dense points the Notes allow, with sufficient contrast against the basemap and an optional outline, as the Notes ask.
- A good version shows: a view fitted to the data bounds, as the Notes ask, with every point inside the frame and a zoom level whose map detail matches the data's extent.
- A good version shows: the attribution of the tile provider or of the outlines' source, as the Notes ask, as readable text in a corner of the map or directly beside it, not covered by markers or legends.
- A good version shows: a legend or color bar for the optional value, when it drives marker color or size, naming the variable and placed clear of the attribution.
- Expected, not a defect: plain outlines without street detail where the runtime can't load tiles, the tiles' own labels, roads and textures showing around the markers and partly covered by them, a tile style whose colors do not follow the page theme, and markers overlapping where points lie close together.
