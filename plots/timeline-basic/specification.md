# timeline-basic: Event Timeline

## Description

A timeline visualization that displays events and milestones along a temporal axis. Events are represented as points or markers with accompanying labels, making it easy to understand the sequence and timing of events. This plot type excels at showing chronological progressions and is particularly effective for communicating project milestones, historical events, or any time-ordered sequence of occurrences.

## Applications

- Visualizing historical events for educational presentations or museum displays
- Telling the story of a person, a place or an organization from the first event to the last
- Tracking the milestones and deliverables of a project, whatever its field
- Presenting a plan to stakeholders, with its milestones in the order and at the distance they are due

## Data

- `date` (datetime) - The date or timestamp when the event occurred
- `event` (string) - The name or short description of the event; one that says what happened on that date, such as a start or a finish, reads better than the name of a longer activity
- `category` (string, optional) - A grouping category for color-coding related events
- Size: 5-50 events for readability
- Spacing: uneven, the way events fall in practice, with a few close together and some gaps clearly longer than others; real events keep their own dates
- Example: one story from its first event to its last, named in the title or a subtitle, with a date, a short name and, where it helps, a category for each event; the events are invented, or real ones with their true names and dates

## Notes

- Horizontal orientation is most common for reading left-to-right
- Alternate label positions above and below the axis to prevent text overlap
- Use clear date formatting appropriate to the time scale (days, months, years); a date printed with each event's name is the easiest to read, ideally fine enough that neighboring events do not share one
- Date ticks read best close to the events, on the time line itself or right beyond the outermost labels, above all where no date is printed with the events
- Consider color-coding by category when multiple event types exist
- Where events crowd, stagger their labels at different distances from the axis; the markers stay at their dates, even where they touch

## What a good version looks like

- A good version shows: one marker per event at its date on a single time axis, horizontal in the most common layout, so the distance between markers is the time between events; markers are never moved or evenly spaced to make room for labels.
- A good version shows: each event's label close to its own marker or to the end of its own connector, closer than to any other event's, so neighboring labels neither collide nor get mixed up; on a horizontal timeline the labels alternate above and below the axis, on a vertical one they may all stand on one side.
- A good version shows: when each event happened, without guesswork: its date is printed at the event, or labeled date ticks with a visible mark are close enough together to read it off, to the month on a timeline of a year or two, to the year on a much longer one. Either is enough, in a format that suits the time scale.
- A good version shows: marker color, if it encodes category as the Notes allow, as one distinct color per category named in a legend.
- A good version shows: the basic variant's event markers, labels and connectors, besides the category colors the Notes allow: no duration bars or spans, second track of events, trend or reference lines, highlighted events or period bands, or callouts beyond the event labels.
- Expected, not a defect: uneven spacing, with clusters of close or touching markers and long empty stretches; connectors of different length, with the marker at either end, on the time line or beside its label; no value axis. Only a marker's date is data, a label's distance from the axis carries no value.
