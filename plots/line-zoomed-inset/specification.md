# line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region

## Description

A main line plot contains a smaller plot that magnifies one marked region of it. A rectangular frame marks the region in the main plot, and two connector lines join the frame to the inset, so the reader sees the full range and a detail that is too small to read at full scale in one figure. Physicists, engineers and machine learning authors use it when the interesting part of a curve, such as the order of nearly identical lines or a short ripple, would vanish in a separate full-scale plot.

## Applications

- Comparing the last epochs of several training runs whose accuracy curves look identical at full scale
- Showing the short ringing of an electrical signal right after a voltage step
- Showing a small peak beside a much larger one in a spectrum or a chromatogram
- Showing how the frequency of one power grid drops and settles right after a power plant trips, within a much longer record

## Data

- `x` (numeric or datetime) - position on the horizontal axis, for example 172 (epoch)
- `y` (numeric) - the measured value, for example 0.871 (accuracy)
- `series` (categorical, optional) - the line a row belongs to, for example "Model A"
- Size: 1 to 4 series with 200 to 2000 rows each; each series that passes through the window has at least 30 rows in the window's x range
- Example: the validation accuracy of three models over 200 epochs that rise together and level off near 0.88, with the window on epochs 170 to 200 and accuracy 0.86 to 0.90, where the inset shows which model ends on top
- The magnified window has a start and an end on x and on y (170 to 200 and 0.86 to 0.90 in the example), set by hand or computed from the rows; the data has no column for them

## Notes

- The inset draws the same rows as the main plot in the same colors and line styles, and its axis limits equal the four sides of the frame exactly
- The inset is larger than the frame in width and in height and makes clear something that is lost or hard to make out at full scale, such as the order of nearly identical lines, the place where they cross, the size of a small gap, or the shape and timing of a ripple
- If the frame already shows that detail as clearly as the inset does, the window is badly chosen
- A line that passes through the window runs from edge to edge of the inset and is cut off at the inset's border: the rows just outside the window are drawn and clipped, so the line does not stop short at the last row inside the window
- The frame is a closed, unfilled rectangle with all four sides visible, also where the window reaches the end of the data: the main axis then leaves a small margin beyond the window, so that side of the frame stands clear of the axis line
- Two connector lines join corners of the same name, such as the frame's upper left to the inset's upper left, also when the inset lies above or below the frame; the two pairs are picked so that the lines reach the frame and the border of the inset, run through neither and do not cross each other
- The connectors may cross a data line or a gridline, but no text. Where a side of the frame and a side of the inset lie on one line, a connector may run along that border
- Frame, connectors and the border of the inset share one neutral tone that no data line has, either the `neutral` or the `muted` anchor; the connectors are thinner than the data lines
- The inset and its tick labels lie inside the main plot in an empty part and cover no data line, tick label or legend; the inset has an opaque background in the page or the elevated color, so the gridlines of the main plot do not show through it, and its own gridlines are optional
- If the data leaves no empty part large enough, the range of the main y axis is extended until the inset fits; this extra room belongs to the plot type, and impossible values in it, such as an accuracy of 1.4, get no tick label
- The inset has its own tick labels with enough decimals to tell neighboring ticks apart, moved to its right or top side where a connector would otherwise run through them; it repeats no axis titles, because the quantities and units are those of the main plot, and it has no title
- With one series, no legend is drawn; with several, one legend or one set of direct labels in the main plot serves both plots
- One window and one inset, both visible in the static image without a hover or a click
- The two axes may be enlarged by different factors; a printed magnification factor is optional, and where one is printed it names its axis (for example "x ×2.7")
- Check values: with a main x axis from 0 to 200, a window from 160 to 190 and an inset 40 percent as wide as the main plot area, x is enlarged by 0.4 × 200 / 30 ≈ 2.7
- Differs from `subplot-mosaic`, which places panels with different content side by side; here the second plot lies inside the first and repeats part of its data. `line-multi` and `line-loss-training` show their lines at one scale only
- References: https://docs.originlab.com/app/zoomed_inset/ and, for the frame and the two connectors, https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.indicate_inset.html

## What a good version looks like

- A good version shows: a closed frame around the window, two connectors from its corners to the inset corners of the same name, and the inset border, all in one neutral tone that no data line has.
- A good version shows: an inset larger than the frame on both axes whose limits equal the frame's sides, with every line in the window running edge to edge, in the main plot's colors and styles.
- A good version shows: a detail in the inset that is lost or hard to make out in the main plot, such as which line ends on top or the shape and timing of a ripple, read off its own tick labels.
- A good version shows: the inset in an empty part of the main plot on an opaque background, covering no data line, tick label or legend.
- Expected, not a defect: extra empty room above or below the data in the main plot, connectors that cross a data line or a gridline, and the gap of a dashed line at the inset's border.
- A good version shows: where the main y range is extended to make room, the inset sits in that room and the data keeps a readable height below or above it.
