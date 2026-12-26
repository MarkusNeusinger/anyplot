# heatmap-cohort-retention: Cohort Retention Heatmap

## Description

A triangular heatmap displaying user retention rates across signup cohorts and time periods. Each row represents a cohort (e.g., users who signed up in a specific month), each column represents periods since signup, and cell color intensity indicates the retention percentage. The triangular shape naturally emerges because more recent cohorts have fewer elapsed periods. This visualization reveals retention trends, highlights churn patterns, and enables comparison of cohort quality over time.

## Applications

- SaaS product analytics: tracking weekly or monthly user retention to measure feature stickiness and identify engagement drops
- Mobile app growth: comparing retention curves across acquisition channels or app versions to optimize onboarding
- Subscription business monitoring: identifying seasonal churn patterns and evaluating the impact of retention interventions
- Gaming analytics: measuring player return rates across cohorts to assess content update effectiveness

## Data

- `cohort` (string) - Cohort label representing the signup period (e.g., "Jan 2024", "Feb 2024")
- `period` (integer) - Number of periods since signup (0, 1, 2, ...), where period 0 is the signup period
- `retention_rate` (float) - Percentage of users retained, ranging from 0 to 100; period 0 is always 100%; in invented data a cohort's values stay level or fall from one period to the next, apart from small late rises where the rate counts the users active in each period
- `cohort_size` (integer) - Number of users in each cohort (displayed alongside cohort labels)
- Size: 8-12 cohorts; the first cohort has at least as many periods as there are cohorts, and each later cohort fewer
- Example: Monthly signup cohorts from Jan 2024 to Oct 2024, with monthly retention percentages

## Notes

- Period 0 (signup period) should always show 100% retention for every cohort
- The heatmap should have a triangular shape: the first cohort has the most columns, each subsequent cohort has one fewer
- Use a sequential colormap in which low retention stays close to the page color and high retention stands out most: from light to dark on a light page, from dark to light on a dark page
- Display the retention percentage as text inside each cell
- Show cohort size (number of users) next to each cohort label on the y-axis
- X-axis labels name the unit the periods are counted in: "Month 0", "Month 1", etc. or "Week 0", "Week 1", etc.; invented data counts in the step between cohorts, months for monthly signups and weeks for weekly ones, so that each later cohort has one period fewer
- Consider adding a color bar legend to indicate the retention scale

## What a good version looks like

- A good version shows: a row per signup cohort and a column per period since signup, each cell at its cohort and period, with week or month numbers on the x axis in the unit the Notes ask for.
- A good version shows: the triangular shape the Notes ask for, the first cohort with the most cells and each later cohort with fewer, the remaining positions left empty instead of filled with zeros or a color from the scale.
- A good version shows: a sequential colormap in which high retention stands out most from the page and low retention least, as the Notes ask; a color bar, if drawn, shows the retention scale.
- A good version shows: the retention percentage as text inside every cell, as the Notes ask, legible against light and dark cells alike in both themes, with the signup period reading 100 percent for every cohort.
- A good version shows: each cohort's size next to its cohort label on the y axis, as the Notes ask.
- Expected, not a defect: the empty triangle beyond the staircase edge, a uniform signup column at the strong end of the scale, a steep drop right after signup followed by a slow decline, a slight rise between two late periods of a cohort, and cohorts that differ in level.
