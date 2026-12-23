# timetable-weekly: Weekly Timetable with Event Blocks

## Description

A weekly timetable lays out the days of a week as columns and the time of day down a shared vertical axis, with every event drawn as a filled block from its start to its end. It shows at a glance what happens when, how long each event takes and which events run at the same time. Festivals, conferences, hotels with an activity program, tour operators and schools use it to publish and plan their week.

## Applications

- Publishing the weekly activity program of a hotel or a sports center, with yoga, guided hikes, workshops and evening events
- Planning a conference or festival, with rooms or stages as columns instead of days
- Drawing a class schedule for a school week or a staff rota for a shop

## Data

- `day` (string) - the column of the event, for example Tuesday
- `start` (time of day) - when the event begins, for example 09:00
- `end` (time of day) - when it ends, later than `start` on the same day, for example 10:30
- `title` (string) - the name of the event, for example Guided hike
- `category` (string) - the kind of event, for example Outdoor
- Size: 5 to 7 days with 15 to 35 events in 3 to 5 categories, and at least one pair of events that overlaps in the same day
- Example: the weekly activity program of a mountain hotel, Monday to Sunday from 07:00 to 22:00, with categories such as Outdoor, Wellness, Kids and Evening

## Notes

- The earliest time is at the top, and the height of a block is proportional to its duration
- All columns share one time axis with light hour lines, and days keep their calendar order from left to right
- Events that overlap in the same column stand side by side at reduced width and never cover each other; events that only touch, one ending when the next begins, keep the full column width
- Title and time range are readable inside the block; a short block can show the title alone
- A title is shown exactly as in the data, wrapped at word boundaries and never cut or shortened; the example data therefore gives events that overlap titles short enough for their narrow blocks
- A block with free height below its title shows its time range; in a narrow block the range may stand on two lines
- Blocks are opaque, so that no hour line runs through their text, and touching blocks are separated by a thin outline and not by a gap in time
- Every event fits its category in name and time of day; rows with the same title are one repeating event, so they share one category and one spelling of the title
- Category colors have a legend
- Differs from `gantt-basic`, where each task has its own row on a continuous date axis; here many events share a column and the axis is the hours of one day
- The reference is the manual of the LaTeX `schedule` package (https://mirrors.ctan.org/macros/latex/contrib/schedule/schedule.pdf), whose drawn example shows day headers along the top, hour labels down the left edge and boxed events carrying their name and time

## What a good version looks like

- A good version shows: one column per day in calendar order, each headed by its day name, and one shared time axis down the left with the earliest hour at the top and light hour lines across all columns.
- A good version shows: every event as a filled block in its day's column whose top and bottom sit at its start and end times, so a block's height reads as its duration against the hour lines.
- A good version shows: where events overlap in a column, the blocks stand side by side at reduced width with neither covering the other, while events that only touch keep the full column width.
- A good version shows: each block's title readable inside it, with its time range as well where the block is tall enough, and one color per category named in a legend.
- Expected, not a defect: columns with very different numbers of events, empty stretches of the day, narrow blocks where events overlap and short blocks that carry only their title; an uneven week is what the timetable shows.
