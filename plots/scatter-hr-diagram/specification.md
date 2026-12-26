# scatter-hr-diagram: Hertzsprung-Russell Diagram

## Description

The Hertzsprung-Russell (HR) diagram is the iconic astrophysics scatter plot that shows stellar luminosity (or absolute magnitude) versus surface temperature (or spectral class). Stars naturally cluster along the main sequence diagonal, with distinct regions for red giants, supergiants, and white dwarfs, revealing the fundamental relationship between stellar temperature and brightness.

## Applications

- Astrophysics research: classifying stellar populations and studying stellar evolution pathways
- Astronomy education: teaching students about stellar life cycles and spectral classification
- Observational astronomy: determining cluster ages by fitting main sequence turnoff points

## Data

- `temperature` (numeric) - Surface temperature in Kelvin (range ~2,000-40,000 K)
- `luminosity` (numeric) - Luminosity relative to the Sun (log scale, range ~0.0001-1,000,000)
- `spectral_type` (categorical) - Spectral classification (O, B, A, F, G, K, M)
- `star_name` (string) - Star identifier for notable labeled stars
- `region` (categorical) - Classification region (main sequence, red giants, supergiants, white dwarfs)
- Size: 100-500 stars representing different stellar populations
- Example: Synthetic dataset spanning all spectral types with the Sun as a marked reference point
- A synthetic main sequence passes roughly through 100,000 solar luminosities at 35,000 K (O stars, far brighter than red giants), 40 at 10,000 K, 1 at 5,772 K and 0.003 at 3,000 K; synthetic white dwarfs ideally form a narrow sloping band, near 0.02 at 20,000 K and 0.0015 at 10,000 K

## Notes

- X-axis must be reversed (high temperature/blue on left, low temperature/red on right) following the astrophysical convention
- Y-axis should use logarithmic scale for luminosity
- Points should be color-coded by spectral type using conventional colors (blue for O/B, white for A, yellow for F/G, orange for K, red for M); in the Imprint palette a pale tone can stand for white, amber for yellow and ochre for orange, and a lighter shade can tell B from O and F from G
- Label the four main regions: main sequence, red giants, supergiants, white dwarfs
- Mark the Sun's position as a distinct reference point
- Optional: include secondary x-axis labels showing spectral class (O, B, A, F, G, K, M)

## What a good version looks like

- A good version shows: the temperature axis reversed, hot stars on the left and cool stars on the right, as the Notes require, and luminosity on a logarithmic y axis increasing upward, as the Notes ask, with every star at its own temperature and luminosity.
- A good version shows: points color-coded by spectral type in the conventional order the Notes give, the bluest colors at the hot end and the reddest at the cool end, with neighboring types distinguishable in both themes.
- A good version shows: the four regions the Notes name, each labeled at its own population: the main sequence as a diagonal band from upper left to lower right, in synthetic data roughly along the values the Data section gives, red giants and supergiants above it, white dwarfs below it toward the hot side.
- A good version shows: the Sun marked as a distinct reference point, as the Notes ask, at its own temperature and luminosity on the main sequence, with a marker that stands out from the stars around it.
- A good version shows: spectral class letters, if added as the Notes allow, as secondary x-axis labels in the order O, B, A, F, G, K, M from the hot side to the cool side, each at its temperature range.
- Expected, not a defect: a dense, overlapping band of points along the main sequence, large empty areas between the populations, far fewer giants, supergiants and white dwarfs than main-sequence stars, and a temperature axis that reads backward.
