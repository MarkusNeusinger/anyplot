# chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts

## Description

A CIE 1931 chromaticity diagram shows the chromaticity of every visible color, without its brightness, as a horseshoe-shaped region in the x, y plane. The curved edge is the spectral locus of monochromatic light, labeled in nanometers, and the straight line of purples closes it. Display gamuts drawn as triangles, a white point and a few sample chromaticities sit on top of it, so display and lighting engineers, phosphor researchers and photographers can compare devices and light sources and see which colors a set of three primaries can and cannot reach.

## Applications

- Comparing the sRGB and Rec. 2020 gamuts of a monitor or a video standard against everything the eye can see
- Placing the chromaticities of LEDs or phosphors next to the D65 white point when designing a light source
- Teaching why no display with three primaries can show every visible color, since any triangle inside the curved outline leaves part of it uncovered

## Data

- `layer` (categorical) - what a row belongs to: `locus`, `gamut`, `white point` or `sample`
- `name` (string) - the object the row belongs to, for example `sRGB`, `Rec. 2020`, `D65` or a sample's name; locus rows share one name
- `wavelength_nm` (numeric) - wavelength in nanometers, on locus rows only, empty elsewhere
- `x` (numeric) - CIE 1931 chromaticity x, for example 0.0743 at 520 nm
- `y` (numeric) - CIE 1931 chromaticity y, for example 0.8338 at 520 nm
- Size: 65 locus rows (380 to 700 nm in 5 nm steps), three rows per gamut (one per primary), one white-point row and 4 to 8 sample rows
- Example: the locus computed from the CIE 1931 2-degree standard observer color matching functions (CIE, DOI 10.25039/CIE.DS.xvudnb9b, CC BY-SA 4.0) as x = X/(X+Y+Z) and y = Y/(X+Y+Z), written into the code with its source; sRGB and Rec. 2020 gamuts, D65 and a few invented sample chromaticities, marked as invented

## Notes

- Compute the locus from the CIE 1931 2-degree color matching function table, cited in the code, as x = X/(X+Y+Z) and y = Y/(X+Y+Z); do not trace the outline by hand or fit it with a spline
- Draw the locus as one curve with wavelength marks in nm, fewer at its crowded short- and long-wavelength ends (for example every 10 nm from 460 to 620 nm and only a few beyond), and close it with a straight line of purples from the 380 nm end to the 700 nm end
- Give x and y the same scale, so the horseshoe keeps its true shape; both axes are labeled CIE x and CIE y and run from 0 to about 0.8 and 0 to about 0.9
- Fill the inside of the outline with each point's x, y converted to sRGB (at a fixed luminance, then normalized), clipped where it falls outside the sRGB triangle, so the fill is only approximate there; these colors are the quantity the diagram shows, so the fill follows them and not an Imprint ramp; the fill ends at the outline, and the plot background stays plain outside it
- Draw each gamut as a closed, named triangle: sRGB with primaries (0.64, 0.33), (0.30, 0.60) and (0.15, 0.06); Rec. 2020 with primaries (0.708, 0.292), (0.170, 0.797) and (0.131, 0.046); the outlines must stay visible on top of the colored fill, for example with a dark or light line and a contrasting halo
- Mark the D65 white point at (0.3127, 0.3290) and label it
- Samples are 4 to 8 invented chromaticities, for example LEDs or phosphors, that lie inside the outline; mark and name them, and say in a caption or the legend that they are invented
- Check values: three results a correct implementation reproduces from its own locus and triangles, never hard-coded. (1) The Rec. 2020 primaries lie on the locus at 630, 532 and 467 nm (https://en.wikipedia.org/wiki/Rec._2020). (2) The Rec. 2020 triangle covers 63.6 percent of the x, y area inside the outline when the locus is taken in 5 nm steps, or 63.4 percent with a 1 nm table (https://arxiv.org/html/2610.07988). (3) The locus at 520 nm lies at x = 0.0743, y = 0.8338
- Differs from `smith-chart-basic`, which plots radio frequency impedance on a polar grid; this spec is about color science
- Reference: https://en.wikipedia.org/wiki/CIE_1931_color_space

## What a good version looks like

- A good version shows: the horseshoe-shaped spectral locus on x and y axes of equal scale, closed by a straight line of purples, with wavelength marks in nm that thin out at the crowded ends, as the Notes ask.
- A good version shows: the inside of the outline filled with approximate sRGB colors for each chromaticity, the fill ending at the outline and the background outside it plain.
- A good version shows: the sRGB and Rec. 2020 gamuts as closed, named triangles whose corners sit at the primaries the Notes give, the Rec. 2020 corners touching the locus, and outlines that stay readable on the colored fill in both themes.
- A good version shows: the D65 white point and every sample as labeled marks inside the outline, with the samples identified as invented.
- Expected, not a defect: the few wavelength marks near the 380 nm and 700 nm ends sitting close together, a fill whose colors lie outside the Imprint ramps, colors that look clipped or flat outside the sRGB triangle, and a line of purples without wavelength marks.
- A good version shows: where wavelength labels would crowd near the curve's ends, only a few are printed and each one stays next to its own mark on the locus.
