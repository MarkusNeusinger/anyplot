# star-chart-constellation: Star Chart with Constellations

## Description

A celestial map that plots stars on a sky projection (stereographic or azimuthal equidistant) with constellation stick-figure lines connecting notable stars. Star apparent magnitudes are represented by point size (brighter stars appear larger), and a coordinate grid overlays the chart for orientation. In the dark theme, a dark background mimics a night sky, making this an intuitive tool for identifying constellations and planning observations.

## Applications

- Amateur astronomy: planning observing sessions by visualizing which constellations are visible at a given time and location
- Education: teaching students celestial navigation, star identification, and the geometry of the celestial sphere
- Planetarium software: rendering an interactive or static sky view for public outreach and exhibits

## Data

- `star_id` (string) - unique identifier or common name for each star (e.g., "Sirius", "HIP 32349")
- `ra` (float) - Right Ascension in hours (0-24) or degrees (0-360)
- `dec` (float) - Declination in degrees (-90 to +90)
- `magnitude` (float) - apparent visual magnitude (lower values = brighter stars, typically -1.5 to 6.5)
- `constellation` (string) - IAU constellation abbreviation the star belongs to (e.g., "Ori", "UMa")
- `links` (text) - the IDs of the stars this star's constellation stick-figure lines run to, separated by `;`, empty for a star outside the figures; each line is listed at one of its two stars
- Size: 100-500 real stars covering 20-30 constellations, each at its catalogue position and magnitude and under its real name or catalogue number; a sky with fewer stars is better than one filled up with random points
- Example: the stars of the figures shown, and with them every other star down to about magnitude 2 inside the sky boundary, such as Procyon, Spica or Fomalhaut

## Notes

- Use a stereographic or azimuthal equidistant projection so the circular sky boundary looks natural
- Draw the sky as it looks from the ground, not mirrored. On a chart centred on the north celestial pole, right ascension grows clockwise (with 0h at the top, 6h is on the right), against the stars' counterclockwise turn around the pole during the night; on a chart centred on the south celestial pole it grows counterclockwise; on a chart centred elsewhere, with north at the top, it grows to the left
- Invert magnitude for point sizing: brighter stars (lower magnitude) should map to larger points
- Draw constellation lines as thin, semi-transparent lines connecting star pairs
- Label constellation names near the centroid of each constellation's star group; a name that moves to stay readable remains closer to its own figure than to any other
- Use a dark navy or black sky with white or pale-yellow stars in the dark theme; in the light theme, either keep a dark sky disc or use the printed-atlas style of dark stars on a light ground
- Draw a coordinate grid (RA/Dec) with labeled tick marks at regular intervals
- Optionally include the ecliptic line as a dashed curve and the Milky Way band as a faint filled region
- Limit displayed stars by a magnitude threshold (e.g., mag <= 5.0) to avoid clutter

## What a good version looks like

- A good version shows: only real stars, each at its catalogue right ascension and declination, never random points between them and none moved to clear a label, in a stereographic or azimuthal equidistant projection with a round sky boundary. The constellations have the shape known from the sky and are not mirrored.
- A good version shows: point size falling with magnitude, as the Notes ask, the brightest stars the largest dots and the faintest still visible; white or pale yellow stars on a dark navy or black sky in the dark theme, and in the light theme a dark sky disc or dark stars on a light ground, as the Notes allow.
- A good version shows: constellation stick figures as thin, semi-transparent lines that join exactly the star pairs in the data and end on their stars, fainter than the stars, with each constellation's name at or beside its own figure and closer to it than to any other.
- A good version shows: a right ascension and declination grid drawn in the same projection as the stars, with labeled tick marks at regular intervals, as the Notes ask, and fainter than the stars and constellation lines.
- A good version shows: the ecliptic, if drawn as the Notes allow, as a dashed curve, and the Milky Way, if drawn, as a faint filled band behind the stars, neither competing with the constellation figures.
- Expected, not a defect: many faint stars as tiny dots or empty sky between the figures, no stars fainter than the magnitude limit the Notes allow, stars that belong to no stick figure, constellation shapes stretched toward the edge of the projection, and in the light theme a dark sky disc or the printed-atlas style.
