# line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)

## Description

A Marey train schedule, also called a graphic timetable or stringline chart, plots the stations of one railway line on the vertical axis at their real distance along the line, the time of day on the horizontal axis, and one line per trip. The slope of a line is the train's speed, a flat segment is a stop, and a crossing shows where and when two trains meet. The chart goes back to the railway engineer Charles Ibry in the 1840s and was popularized by Étienne-Jules Marey. Railway and transit planners use it to build timetables and to find conflicts, delays and bunching at a glance.

## Applications

- Building a timetable for a line that mixes fast and slow trains, and checking that every train fits on the tracks
- Finding where trains in opposite directions meet, or where a fast train overtakes a slow one that waits at a station
- Reviewing how a disruption on one trip spreads to the trips that follow it

## Data

- `trip_id` (string) - one train run, for example T105
- `station` (string) - the station name, for example Harbor
- `distance_km` (numeric) - the distance of the station from one end of the line, the same for both directions, for example 42.5
- `time` (time of day) - one arrival or departure of the trip at the station, for example 08:17; a stop is two rows at the same station, one arrival and one departure, and a station passed without a stop has one row or none
- `direction` (string) - the direction of the trip, for example southbound or northbound
- Size: 8 to 14 invented stations, unevenly spaced along the line, and 20 to 60 trips in both directions, none running past midnight
- Example: T105, Harbor, 42.5, 08:17, southbound and T105, Harbor, 42.5, 08:19, southbound describe a two-minute stop at Harbor; a mix of stopping and express trips over a morning service window

## Notes

- Stations are on the vertical axis at their real distance, not evenly spaced, and time runs from left to right, so a steeper line is a faster train
- Each trip is one connected line through its rows in time order and never runs backwards in time; a stop on the way lasts at least a minute and is a flat segment
- The two directions slope opposite ways and differ in color, with a legend naming each direction
- The line has two tracks: trains in opposite directions may meet anywhere, but a train overtakes another in the same direction only at a station; the data respects this rule
- For an overtaking the slower train waits: it is in the station before the faster train comes and leaves after the faster train has gone, and it does not crawl between stations to let the other one pass
- Two trains of the same direction arrive and leave about two minutes or more apart, also at the last station, so that their lines never reach or leave a station at the same point
- Station names label the distance axis, with light grid lines at every station and every hour
- The invented distances are uneven but leave room for every station name at its own grid line, so that no name is moved away from its line or left out
- If a click on a legend entry hides lines, it hides every trip of that direction
- If the lines have hover text, it names the trip under the pointer, and at a stop preferably also the station and the time
- Differs from the existing `network-transport-static` spec, which draws trips as labeled arrows between station nodes; here time is an axis
- Reference: [Charles Ibry](https://en.wikipedia.org/wiki/Charles_Ibry), who devised the chart for the Paris to Le Havre line

## What a good version looks like

- A good version shows: every station on the vertical axis at its real distance, labeled with its name, with uneven gaps between stations, and time of day running left to right with hour labels, and light grid lines at every station and hour kept behind the trip lines.
- A good version shows: each trip as one connected line that only moves forward in time, sloping steeper where the train runs faster and flat where it stops at a station.
- A good version shows: the two directions sloping opposite ways in two distinct colors, both named in a legend, with express and stopping trips distinguishable by their slope and number of flat segments.
- A good version shows: same-direction lines crossing only at a station row, where the overtaken train has a flat waiting segment, while opposite-direction lines may cross anywhere between stations.
- A good version shows: where many lines crowd together, thin lines that keep each trip traceable from end to end, with every line still at its stations and times.
- Expected, not a defect: a dense web of crossing lines, many nearly parallel lines in each direction, short flat stop segments that are only a few pixels wide, and overlapping flat segments where two trains stand at one station at the same time.
