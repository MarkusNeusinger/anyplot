# stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples

## Description

A stem-and-leaf plot splits each number into a stem (its leading digits) and a leaf (its last digit), and writes the leaves of each stem as a row of digits beside it. The rows form a sideways histogram that still keeps every single value readable, so the shape, the median and the mode of a small sample can be read directly from the digits. Schools and introductory statistics courses use it for small samples, and the back-to-back form compares two groups along one common column of stems.

## Applications

- Showing the exam scores of one class, or of two classes back to back
- Teaching how to read the median, the mode and the shape of a distribution
- Listing a short series of whole-number measurements, such as waiting times in minutes

## Data

- `value` (numeric) - one observation, for example the exam score 63
- `group` (categorical, optional) - one of two levels that picks the side of the back-to-back form, for example Class A
- Size: 20 to 60 rows
- Example: exam scores between 40 and 100 for one class, or for two classes of about 25 students each; stems and leaves are calculated from `value` and are not columns

## Notes

- The stems stand in one column in numeric order, separated from the leaves by a vertical line
- Leaves are sorted outward from the stem, smallest digit first, on both sides of a back-to-back plot
- Every value appears exactly once, so a repeated value repeats its leaf
- Stems without leaves stay in place as empty rows
- All digits have the same width and spacing, so row length shows frequency
- Values finer than the leaf unit are rounded to it first
- A key such as `6 | 3 = 63` explains how to read it
- Check values: 44, 46, 47, 49, 63, 64, 66, 68, 68, 72, 72, 75, 76, 81, 84, 88, 106 give the rows `4 | 4679`, `5 |`, `6 | 34688`, `7 | 2256`, `8 | 148`, `9 |` and `10 | 6` ([source](https://en.wikipedia.org/wiki/Stem-and-leaf_display))
- Differs from `stem-basic`, which is the signal processing plot of markers on vertical lines, and from `histogram-basic`, whose bars hide the single values
- Reference: https://onlinestatbook.com/2/graphing_distributions/stem.html

## What a good version looks like

- A good version shows: one column of stems in numeric order, divided from the leaves by a vertical line, with every value of the data present as exactly one leaf digit.
- A good version shows: leaves sorted outward from the stem, smallest first, set in digits of equal width and spacing so that each row's length reads as its frequency.
- A good version shows: where a stem has no values, its row stays in place with no leaves, keeping the gaps of the distribution visible.
- A good version shows: where the data has a group column, the two groups back to back on either side of the shared stem column, each side labeled with its group name.
- A good version shows: the basic variant's stems, dividing line, leaves, reading key such as 6 | 3 = 63 and, where the data has a group column, the two group names; no histogram bars, density curves, reference lines such as a median or mean, highlights or callouts.
- Expected, not a defect: rows of very different length, empty stem rows, repeated leaf digits and the lack of a numeric frequency axis, which are inherent to the display.
