# profile-semantic-differential: Semantic Differential Profile (Polarity Profile)

## Description

A semantic differential profile, also called a polarity profile, compares the image of two to four objects across a list of opposite word pairs. Each row is one pair, with the low-end word on the left and the high-end word on the right of a shared 1 to 7 rating scale, and each object's mean rating per pair is marked on its row. Joining an object's marks from top to bottom draws its profile, so the viewer sees at a glance where the objects agree, where they diverge, and which side of neutral each one leans toward. Brand and destination researchers, psychologists and user experience teams use it to summarize semantic differential surveys.

## Applications

- Comparing the image of a brand with that of two competitors on pairs such as old-fashioned / modern and cheap / premium
- Showing how visitors perceive two or three travel destinations on pairs such as quiet / lively and expensive / affordable
- Comparing two versions of an app on pairs such as confusing / clear and slow / fast after a redesign

## Data

- `item_order` (integer) - position of the word-pair row from top to bottom, for example 3
- `left_pole` (string) - word at the low end of the scale (rating 1), for example quiet
- `right_pole` (string) - opposite word at the high end of the scale (rating 7), for example lively
- `group` (string) - the rated object, for example Port Alvera
- `mean_rating` (numeric) - mean rating over all respondents on the 1 to 7 scale, for example 4.6
- Size: 6 to 15 word pairs and 2 to 4 groups, one row per pair and group
- Example: an invented survey of three travel destinations with clearly invented names, such as Port Alvera and Lake Morvin, rated on ten pairs of clear opposites

## Notes

- All rows share one horizontal rating scale from 1 to 7, with ticks at the seven scale points, and a vertical line, labeled as neutral, marks the middle at 4 and does not run through its label
- Each row shows its left word beside the low end and its right word beside the high end of the scale, so the rows read as a vertical list of word pairs
- Rows run from top to bottom in `item_order`
- Each group has its own color and one marker per row at its mean rating, joined from top to bottom in item order with straight segments
- The segments only guide the eye, because there are no values between two rows; they are never smoothed
- Every marker keeps a recognizable shape and color where another group's line or the neutral line meets it
- A legend, or a label at the end of each line, names the groups
- Where the markers have hover text, it names both words of the row, the group and the mean rating of the marker under the pointer
- Differs from `parallel-basic`, where every axis is another, normalized variable; here all rows share one rating scale between two opposite words. `radar-multi` closes each profile to a polygon around a center, and `bar-diverging-likert` shows the share of each answer, not a mean
- Reference: https://digitalinstitute.com.tr/en/blog/what-is-a-semantic-differential-scale/ (seven scale points with a neutral middle, one row per word pair, means connected into a profile per group)

## What a good version looks like

- A good version shows: one row per word pair in item order from top to bottom, the left word beside the low end and the right word beside the high end of the row, both legible.
- A good version shows: a single horizontal 1 to 7 scale shared by all rows, its seven points marked, and a vertical line at the neutral middle of 4 that stays visually behind the profiles and does not run through its own label.
- A good version shows: one profile per group in its own color, a marker on every row at the group's mean rating, joined top to bottom by straight segments that are never smoothed.
- A good version shows: a legend or end-of-line labels naming every group by its color, distinguishable in both themes.
- Expected, not a defect: profiles that cross each other, markers that nearly coincide where groups rate a pair alike, a profile line that touches the edge of another group's marker, and segments that zigzag between rows.
- A good version shows: where markers of different groups nearly coincide on a row, marker shape, outline or size keeps each group's marker distinguishable, and every marker stays at its mean rating.
