# gantt-basic: Basic Gantt Chart

## Description

A Gantt chart is a horizontal bar chart that visualizes project schedules and timelines. Each task is represented as a horizontal bar spanning from its start date to end date, making it easy to see task durations, overlaps, and the overall project timeline at a glance. Gantt charts are essential for project management, helping teams understand task sequences and identify scheduling conflicts.

## Applications

- Project management, to show what is planned when and which tasks overlap
- Resource planning with bars colored by team or machine, to see where one of them has overlapping tasks
- Manufacturing and production scheduling to coordinate sequential operations
- Event planning timelines to coordinate multiple parallel activities

## Data

- `task` (str) - Name or description of the task
- `start` (datetime) - Start date/time of the task
- `end` (datetime) - End date/time of the task, the moment its bar stops; where the table gives the last day of work instead, the bar runs to the end of that day, so a one-day task still has a visible bar
- `category` (str, optional) - Category or group for color coding tasks
- `status` (str, optional) - Task state for color coding, e.g. done, in progress, planned
- Size: 5-30 tasks for optimal readability
- Example: the plan of one project or other piece of work, its tasks in a few phases or groups that fit them, with durations that suit the tasks and dates in a sequence the work could really follow

## Notes

- Horizontal bars should be clearly visible on a time axis (x-axis)
- Use clear date formatting on the x-axis (consider date range when choosing format)
- Consider color coding by category or status for better visual grouping
- Tasks should be ordered logically (by start date or category)
- A vertical line may mark the current date, or in an invented plan an assumed one inside the schedule; a short label beside it or in the legend names it, such as "Today", or "As of" followed by the date
- Ensure adequate spacing between task bars for readability

## What a good version looks like

- A good version shows: one horizontal bar per task, each on its own row, running from the task's start date to its end date on a shared time axis, so bar length is the task's duration; bars sit at their dates and are never shifted or resized to tidy the layout, and rounded ends, if used, stay inside those dates.
- A good version shows: tasks in a logical order, as the Notes ask: by start date, so the bars step across the chart like a staircase, or by category, so related tasks sit together, with each task's name at its own row.
- A good version shows: bars of one thickness with a visible gap between neighboring rows, and color, if it encodes category or status as the Notes allow, as one distinct color per value named in a legend.
- A good version shows: ticks on the time axis in an even rhythm that suits the range, such as weekly or monthly: few enough to read easily, close enough to tell roughly when each bar starts and ends; where they are dates, each tick's month (or quarter or year, on a long axis) is clear and the chart gives the year.
- A good version shows: the basic variant's task bars only, besides the colors and current-date line the Notes allow, a short duration label per bar if drawn, and shading up to that line if the chart explains it: no percent-complete fills, dependency arrows, summary bars, other reference lines, highlights or callouts.
- Expected, not a defect: tasks that overlap in time, idle gaps between tasks, bars of very different length, including a very short one, and a current-date line that cuts through the bars it crosses; an uneven schedule is the point of the chart, not an imbalance to fix.
