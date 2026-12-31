# lightcurve-transit: Astronomical Light Curve

## Description

A time-series plot showing the brightness of an astronomical object over time, designed to reveal exoplanet transit events as characteristic dips in flux. The plot displays photometric measurements with error bars against orbital phase, with a fitted transit model overlay. This visualization is fundamental in observational astronomy for detecting and characterizing planetary transits, variable stars, and other periodic brightness variations.

## Applications

- Detecting exoplanet transits in Kepler/TESS photometric survey data by identifying periodic flux dips
- Classifying variable stars (Cepheids, eclipsing binaries) through phase-folded brightness patterns
- Monitoring supernova brightness evolution over weeks to months for distance calibration

## Data

- `time` (float) - Observation time in days (e.g., BJD - 2457000) or orbital phase
- `period` (float) - Orbital period in days, used to fold `time` to orbital phase; not needed when `time` is already a phase
- `flux` (float) - Normalized brightness/flux relative to baseline (e.g., 0.99-1.01)
- `flux_err` (float) - Measurement uncertainty for each flux value
- `model_flux` (float) - Best-fit transit model prediction at each time point
- Size: 200-1000 data points covering multiple transit events or one phase-folded period
- Example: Simulated exoplanet transit with ~1% depth, quadratic limb-darkened model

## Notes

- Y-axis should show relative flux (not magnitude) with the transit dip going downward
- Error bars on each data point are essential for conveying measurement precision
- Include a smooth model curve overlaid on the scatter data to show the fitted transit shape: a steep ingress and egress and between them a broad bottom, slightly rounded by limb darkening or flat in a model without it; not a bell curve, and V-shaped only if the picture calls the transit grazing
- Data should be phase-folded (time mapped to orbital phase) to stack multiple transits; by convention mid-transit is phase 0 in the middle of the axis, which runs from -0.5 to 0.5 or shows a cut-out around the transit; an axis from 0.0 to 1.0 with the transit in its middle is accepted
- Use a clean, minimal style appropriate for scientific publication

## What a good version looks like

- A good version shows: relative flux on the y axis, not magnitude, as the Notes ask, with a flat out-of-transit baseline at the normalized level and the transit as a dip going downward.
- A good version shows: the transits stacked by phase folding into one dip on an orbital phase axis, as the Notes ask; every measurement sits at its own x value and flux.
- A good version shows: an error bar on each data point, as the Notes ask, light enough that the points and the dip stay visible through them.
- A good version shows: a smooth model curve drawn over the scatter, as the Notes ask, distinct from the points in both themes, flat outside the transit, with steep sides and a bottom that takes most of the dip's own width; printed figures fit the curve, a depth being its lowest point unless it is named as the squared radius ratio.
- Expected, not a defect: a dip that is tiny against the flux level, scatter that is a good fraction of the transit depth, a dense band of overlapping points and error bars along the baseline, a transit that fills only a narrow slice of the phase axis, and a flux axis that does not start at zero.
