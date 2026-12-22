# area-daylight-twilight: Daylight and Twilight Chart over the Year

## Description

For one place, the chart shows the days of the year on the x-axis and the clock time from 0 to 24 hours on the y-axis, with nested filled bands for night, astronomical twilight, nautical twilight, civil twilight and daylight. Read along a vertical line, it tells when it gets light and dark on that day; read across, it shows how the day lengthens and shortens through the seasons. Hikers, travelers, photographers and sailors use it to see at a glance when there is light to work by.

## Applications

- Planning a long hike or a sailing trip: how many hours of daylight and usable civil twilight a week in May or October offers
- Timing photographs at dusk: when the blue hour of civil and nautical twilight starts on a given date
- Estimating how long streets need lighting: the hours from civil dusk to civil dawn summed over the year

## Data

- `date` (date) - the calendar day, one row per day
- `astronomical_dawn` (time of day) - local clock time when the center of the sun rises to 18 degrees below the horizon; empty when the event does not occur
- `nautical_dawn` (time of day) - local clock time when the sun reaches 12 degrees below the horizon in the morning; empty when the event does not occur
- `civil_dawn` (time of day) - local clock time when the sun reaches 6 degrees below the horizon in the morning; empty when the event does not occur
- `sunrise` (time of day) - local clock time of sunrise (sun center 0.833 degrees below the horizon); empty when the event does not occur
- `sunset` (time of day) - local clock time of sunset (sun center 0.833 degrees below the horizon); empty when the event does not occur
- `civil_dusk` (time of day) - local clock time when the sun sinks to 6 degrees below the horizon in the evening; empty when the event does not occur
- `nautical_dusk` (time of day) - local clock time when the sun sinks to 12 degrees below the horizon in the evening; empty when the event does not occur
- `astronomical_dusk` (time of day) - local clock time when the sun sinks to 18 degrees below the horizon in the evening; empty when the event does not occur
- Size: 365 days for one place, computed offline from the position of the sun
- Example: Zurich (47.37 N, 8.54 E), 2025, time zone Europe/Zurich; row for 2025-03-21: 04:42, 05:20, 05:56, 06:26, 18:40, 19:10, 19:46, 20:24

## Notes

- The twilight borders are the times when the center of the sun is 6, 12 and 18 degrees below the horizon; sunrise and sunset use 0.833 degrees below the horizon, for refraction and the radius of the sun ([sunrise equation](https://en.wikipedia.org/wiki/Sunrise_equation), [twilight](https://en.wikipedia.org/wiki/Twilight))
- The bands are nested, never cross, and run from dark at night to light at midday: night, astronomical, nautical and civil twilight, daylight, then the same twilight bands in reverse order up to night again
- Color the bands as ordered steps of one sequential ramp, with night at its dark end and daylight at its light end in both the light and the dark theme, so the nesting reads without the legend; a legend or direct labels name each band
- The y-axis spans exactly 00:00 to 24:00 with hour ticks; the x-axis shows months
- With daylight saving time, all borders jump by about one hour on both change dates; keep the jump in the data rather than smoothing it, and name the place and the time zone in the title
- Where astronomical dusk falls after midnight, as in Zurich in June, the band continues from 00:00 of the next date at the lower edge
- At high latitudes an empty time is never drawn as zero: when the sun stays less than 18 degrees below the horizon, night is left out and twilight runs through midnight
- Differs from the existing `band-basic` spec, which has one band around a center line; here nested bands fill the whole day
- Check values: Zurich (47.37 N, 8.54 E, Europe/Zurich) has sunrise 05:29 and sunset 21:26 on 21 June 2025, and sunset 16:37 on 21 December 2025, each to within a minute ([timeanddate June 2025](https://www.timeanddate.com/sun/switzerland/zurich?month=6&year=2025), [timeanddate December 2025](https://www.timeanddate.com/sun/switzerland/zurich?month=12&year=2025))

## What a good version looks like

- A good version shows: the days of the year on the x-axis with month ticks and the clock time from 00:00 to 24:00 on the y-axis, the whole day filled by bands with no gaps between them.
- A good version shows: nested bands for night, astronomical, nautical and civil twilight, and daylight, colored in steps of one sequential ramp with night at its dark end and daylight at its light end in both themes, and named by a legend or labels.
- A good version shows: a title naming the place and the time zone, and, where the place observes daylight saving time, a step of about one hour in every border at both changes.
- Expected, not a defect: vertical steps in all band borders on the two daylight saving dates, and a sliver of twilight at the bottom edge in summer where astronomical dusk falls after midnight.
- A good version shows: where a dusk falls after midnight, its band continuing from 00:00 at the lower edge, and where an event does not occur, night left out rather than a border drawn at zero.
