# scatter-ashby-material: Ashby Material Selection Chart

## Description

A log-log scatter plot comparing two material properties (e.g., Young's modulus vs. density) with material families displayed as labeled bubble regions. Developed by Michael Ashby for systematic material selection in engineering design, this chart enables rapid visual comparison of material classes across multiple property dimensions. It is a standard tool in materials science and mechanical engineering education.

## Applications

- Selecting lightweight yet stiff materials for aerospace structural components by comparing Young's modulus against density
- Comparing thermal conductivity versus cost across material families for heat exchanger design
- Teaching materials science students to reason about trade-offs between competing material properties

## Data

- `material` (string) - Name of the individual material or data point
- `family` (string) - Material family/class (e.g., "Metals", "Polymers", "Ceramics", "Composites", "Foams", "Natural Materials")
- `property_x` (numeric) - First material property for the x-axis (e.g., density in kg/m^3)
- `property_y` (numeric) - Second material property for the y-axis (e.g., Young's modulus in GPa)
- `landmark` (boolean, optional) - true for the few well-known materials whose names are printed at their points
- Size: about 50-100 different materials across 5-8 material families; a material whose values are not known is left out, not guessed
- Example: Classic density vs. Young's modulus Ashby chart with families including metals, polymers, ceramics, composites, elastomers, foams, and natural materials (woods, bamboo and cork belong here, not to composites or foams)

## Notes

- Both axes must use logarithmic scales to span the wide range of material properties
- Position is the message of this chart, so its values are real even where other charts may invent them: each point is a real material at its typical rounded handbook values, and each family keeps the place, spread and tilt that its members give it. For modulus against density, for example, steel lies near 7,800 kg/m³ and 210 GPa, aluminum near 2,700 and 70, and cork near 180 and 0.03
- Show each material family as one closed colored envelope, rounded or convex, that follows the spread of its points; keep the points small enough that the filled regions carry the picture
- Each family region should have a clear text label
- Name a handful of well-known materials at their points, where there is room and the text stays clear of points, outlines and family labels
- Include axis labels with property name and units
- Label the axes at least at every power of ten, or at evenly spaced powers where the range is very wide, and leave enough room that every region lies inside the frame
- Use distinct colors for each material family
- Optionally include guide lines of a constant performance index that suits the two properties shown (for light, stiff parts E/ρ for a tie, E^(1/2)/ρ for a beam, E^(1/3)/ρ for a panel)

## What a good version looks like

- A good version shows: both axes on logarithmic scales, each labeled with its property name and units, and every material's point at typical real values of both properties, so that a known material sits where an engineer expects it.
- A good version shows: each family as one closed region in a color distinct from the other families, which takes in all its points with a small margin and reads as an area even with few or nearly aligned points; the points and any overlapping neighbor region stay visible in both themes.
- A good version shows: a readable text label naming each family on or beside its region, tied to that region alone by its place or by a thin line, and clear of points and outlines; these labels are the color key, so no legend repeats the names.
- A good version shows: where there is room, a handful of well-known materials named at their points, in text about the size of the tick labels and clearly subordinate to the family names, so that the reader can place the families by materials they know; the other points stay unlabeled.
- A good version shows: guide lines of a constant performance index, if drawn, straight and parallel for one index, lighter than the regions and running through or between them, each labeled beside its line and not crossed by it; the index, and the unit where a value is given, stand in each label or once for all lines.
- Expected, not a defect: family regions that overlap or touch where property ranges truly coincide, elongated or tilted envelopes, families of very different extent, points bunched inside their envelope, and large empty areas of the chart.
