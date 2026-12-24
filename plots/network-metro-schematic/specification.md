# network-metro-schematic: Schematic Metro Map with Lines and Interchanges

## Description

A schematic metro map draws each transit line as one colored path through its named stations and marks every station where passengers can change lines with a special interchange symbol. It gives up true distances and directions for an even grid of horizontal, vertical and 45-degree segments, so the order of stops and the places to change are easy to follow. Transport operators, tourist offices and city planners use it to show how to get around a network at a glance.

## Applications

- Showing passengers a metro, tram or bus network with its lines, stops and interchanges
- Comparing planned line extensions against the existing network
- Drawing a study plan, a project roadmap or a trail network in metro map style

## Data

- `line` (categorical) - the line a row belongs to (e.g., "Line A")
- `stop_order` (integer) - the position of the row along its line, starting at 1
- `station` (text) - the station name, empty on a row that is only a bend point between two stops
- `x`, `y` (numeric) - the schematic position on an even grid, the same for a station on every line it belongs to
- Size: 3-6 invented lines with 20-40 stations in total
- Example: rows such as `Line A, 3, Old Market, 5, 3` and `Line A, 4, Harbor, 6, 2`; a small invented city network where several lines cross at a central hub and two lines share a stretch of track

## Notes

- Every segment runs horizontally, vertically or at 45 degrees: its x and y steps are equal in size, or one of them is zero
- Each line is one continuous path in stop order, with roughly even station spacing and no arrows or times
- Lines on a shared track have equal coordinates; shift them at right angles to the track so they run side by side as parallel strokes, in an order without needless crossings: a line that joins and leaves the track on the same side runs on that side
- A station on more than one line, shared track included, is an interchange and gets one symbol spanning all its lines, filled with the page color and outlined in the text color; every other station gets a tick or dot in its line's color that reaches beyond the stroke, so it stays visible on the line
- Station names sit beside their stations without crossing any line, and every line is named at one of its ends or in a legend; where space is tight, a name can be set in two rows
- Axes are hidden and the x and y scales are equal, so 45-degree segments stay at 45 degrees
- Differs from `network-transport-static`, which draws single trips as directed arrows with route identifiers and times; here a line is one undirected path
- Reference: [Tube map](https://en.wikipedia.org/wiki/Tube_map)

## What a good version looks like

- A good version shows: every line as one continuous thick stroke in its own color, built only from horizontal, vertical and 45-degree segments, with bend points turning without visible gaps.
- A good version shows: every interchange as one symbol filled with the page color and outlined in the text color, spanning all the lines that meet there, and every other station as a mark in its line's color that stands out from the stroke.
- A good version shows: where lines share track, parallel strokes offset side by side at right angles to the track, each line staying visible in its own color.
- A good version shows: every station name beside its own station and never over or under a neighboring interchange, so that it is clear which station it names, clear of the line strokes and far enough from the next name that the two never read as one, and every line named at an end or in a legend.
- A good version shows: hidden axes with equal x and y scales, so the diagram reads as a map and not as a chart.
- Expected, not a defect: positions and distances that do not match real geography, long straight runs, and stretches where several parallel strokes crowd one corridor.
