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
- Example: the 65 locus points from the Notes, written into the code with their source; sRGB and Rec. 2020 gamuts, D65 and a few invented sample chromaticities, marked as invented

## Notes

- Write the 65 locus points below (CIE 1931, 2-degree observer) into the code as they stand and name their source in a comment: National Bureau of Standards Monograph 104, Colorimetry (1968), Table 2(a), a public-domain work of the US government. Take no other table, and do not trace or fit the outline
- Locus points 380 to 440 nm, each as wavelength x y: 380 0.1741 0.0050, 385 0.1740 0.0050, 390 0.1738 0.0049, 395 0.1736 0.0049, 400 0.1733 0.0048, 405 0.1730 0.0048, 410 0.1726 0.0048, 415 0.1721 0.0048, 420 0.1714 0.0051, 425 0.1703 0.0058, 430 0.1689 0.0069, 435 0.1669 0.0086, 440 0.1644 0.0109
- Locus points 445 to 505 nm, each as wavelength x y: 445 0.1611 0.0138, 450 0.1566 0.0177, 455 0.1510 0.0227, 460 0.1440 0.0297, 465 0.1355 0.0399, 470 0.1241 0.0578, 475 0.1096 0.0868, 480 0.0913 0.1327, 485 0.0687 0.2007, 490 0.0454 0.2950, 495 0.0235 0.4127, 500 0.0082 0.5384, 505 0.0039 0.6548
- Locus points 510 to 570 nm, each as wavelength x y: 510 0.0139 0.7502, 515 0.0389 0.8120, 520 0.0743 0.8338, 525 0.1142 0.8262, 530 0.1547 0.8059, 535 0.1929 0.7816, 540 0.2296 0.7543, 545 0.2658 0.7243, 550 0.3016 0.6923, 555 0.3373 0.6589, 560 0.3731 0.6245, 565 0.4087 0.5896, 570 0.4441 0.5547
- Locus points 575 to 635 nm, each as wavelength x y: 575 0.4788 0.5202, 580 0.5125 0.4866, 585 0.5448 0.4544, 590 0.5752 0.4242, 595 0.6029 0.3965, 600 0.6270 0.3725, 605 0.6482 0.3514, 610 0.6658 0.3340, 615 0.6801 0.3197, 620 0.6915 0.3083, 625 0.7006 0.2993, 630 0.7079 0.2920, 635 0.7140 0.2859
- Locus points 640 to 700 nm, each as wavelength x y: 640 0.7190 0.2809, 645 0.7230 0.2770, 650 0.7260 0.2740, 655 0.7283 0.2717, 660 0.7300 0.2700, 665 0.7311 0.2689, 670 0.7320 0.2680, 675 0.7327 0.2673, 680 0.7334 0.2666, 685 0.7340 0.2660, 690 0.7344 0.2656, 695 0.7346 0.2654, 700 0.7347 0.2653
- Draw the locus as one curve with wavelength marks in nm, fewer at its crowded short- and long-wavelength ends (for example every 10 nm from 460 to 620 nm and only a few beyond), and close it with a straight line of purples from the 380 nm end to the 700 nm end
- Give x and y the same scale, so the horseshoe keeps its true shape; both axes are labeled CIE x and CIE y and run from 0 to about 0.8 and 0 to about 0.9
- Fill the inside of the outline with each point's x, y converted to sRGB (at a fixed luminance, then normalized), clipped where it falls outside the sRGB triangle, so the fill is only approximate there; these colors are the quantity the diagram shows, so the fill follows them and not an Imprint ramp; the fill ends at the outline, and the plot background stays plain outside it
- Draw each gamut as a closed, named triangle: sRGB with primaries (0.64, 0.33), (0.30, 0.60) and (0.15, 0.06); Rec. 2020 with primaries (0.708, 0.292), (0.170, 0.797) and (0.131, 0.046); the outlines must stay visible on top of the colored fill, for example with a dark or light line and a contrasting halo
- Mark the D65 white point at (0.3127, 0.3290) and label it
- Samples are 4 to 8 invented chromaticities, for example LEDs or phosphors, that lie inside the outline; mark and name them, and say in a caption or the legend that they are invented
- Check values: three results a correct implementation reproduces from its own locus and triangles, never hard-coded. (1) The Rec. 2020 primaries lie on the locus at 630, 532 and 467 nm. (2) The Rec. 2020 triangle covers 63.6 percent of the x, y area inside the outline. (3) The sRGB triangle covers 33.6 percent of it
- Differs from `smith-chart-basic`, which plots radio frequency impedance on a polar grid; this spec is about color science

## What a good version looks like

- A good version shows: the horseshoe-shaped spectral locus on x and y axes of equal scale, closed by a straight line of purples, with wavelength marks in nm that thin out at the crowded ends, as the Notes ask.
- A good version shows: the inside of the outline filled with approximate sRGB colors for each chromaticity, the fill ending at the outline and the background outside it plain.
- A good version shows: the sRGB and Rec. 2020 gamuts as closed, named triangles whose corners sit at the primaries the Notes give, the Rec. 2020 corners touching the locus, and outlines that stay readable on the colored fill in both themes.
- A good version shows: the D65 white point and every sample as labeled marks inside the outline, with the samples identified as invented.
- Expected, not a defect: the few wavelength marks near the 380 nm and 700 nm ends sitting close together, a fill whose colors lie outside the Imprint ramps, colors that look clipped or flat outside the sRGB triangle, and a line of purples without wavelength marks.
- A good version shows: where wavelength labels would crowd near the curve's ends, only a few are printed and each one stays next to its own mark on the locus.
