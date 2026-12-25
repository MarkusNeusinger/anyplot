# heatmap-calendar: Basic Calendar Heatmap

## Description

A calendar heatmap shows one value per day as the color of a tile in a calendar grid, with weekdays as rows and weeks as columns, and the months named along the top or drawn as a block each. Because every tile stands at its own date, seasons, differences between weekdays and runs of unusual days can be seen at a glance over a whole year or more. Exact levels and small changes are easier to read from a line over time.

## Applications

- Seeing how regularly something happens over a year, such as training sessions or changes to a project
- Comparing weekdays and seasons in daily counts, sales or visits
- Finding runs of unusual days in weather or air quality records
- Showing on which days a daily record has gaps

## Data

- `date` (datetime) - daily dates covering the time range
- `value` (numeric) - measurement or count for each day
- Size: 365-1,100 days, one to three years
- Example: a year or two of an invented daily measurement with a rhythm over the year, such as a season, a slow change or a run of unusual days, alongside any difference between weekdays, and with ordinary day-to-day variation around it

## Notes

- Draw one tile per day, closer to a square than to a thin bar, with weekdays as named rows and calendar weeks as columns, in one run, a run per year or a block per month; each column starts on Monday, or on Sunday where that is the custom, also when the data begin in mid-week
- Show each month's name where its days begin, centered over them or as the header of its block, and name the year; where the days fall in more than one year, name each at its own grid or where it begins; a thin stepped line or a small gap can show where the month changes
- Use a sequential colormap from low to high, or a diverging one centered on the reference for values read as above or below one, such as a deviation from normal; a color scale legend names the value and its unit, if it has one
- Where days are missing, show them as neutral or empty tiles, apart from zero and from low values, and say in the legend or a short note what they are; where zero is left blank or has a color of its own instead of one from the scale, the legend names it too
- The calendar is the main part of the picture and needs no callout or second panel. A highest day, total or streak that is named all the same is true for the data; where several days share the highest value, all are named or marked, or only the value is given

## What a good version looks like

- A good version shows: each day as an equal-sized tile at its own date, closer to a square than to a thin bar, so the grid does not read as seven rows of bars; weekdays are named rows, and each column holds the days of one calendar week from its first weekday to its last, in a month block only those of its month.
- A good version shows: each month's name where its days begin, centered over them or as the header of its block, and the year named in the picture; where the days fall in more than one year, each is named at its own grid or where it begins, so that every tile can be traced to its date.
- A good version shows: a colormap that fits the values, sequential from low to high, or diverging and centered on the reference when they are read as above or below one, and a color scale legend from which a tile's color can be read back as a value or a range of values.
- A good version shows: missing days, where there are any, as neutral or empty tiles that look different in both themes from zero and from low values, with a legend entry or short note that says what they are; days outside the period covered stay blank.
- A good version shows: a pattern over the year from which a reader can say when values run high, low or unusual, such as a season, a slow change or a run of unusual days, with ordinary day-to-day variation around it, and not the same scatter in every month.
- Expected, not a defect: partial first and last weeks that leave the ends ragged, stepped month boundaries, many days near the low end and a few far above, weekly stripes, and, where the grid fills the width, free space above the title and below the legend, because a year of square tiles is far wider than tall.
