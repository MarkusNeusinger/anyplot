# A JavaScript plot must draw the same picture in every time zone

- Date: 2026-12-09
- Proposed: a JavaScript page draws in the time zone of whoever opens it, while the pipeline renders in UTC and never sees an axis move. Of 38 MUI X files with a date column, 14 drew another picture in New York time than in UTC. The options: one more render of the unmodified file in a second zone that must be pixel-identical to the UTC render, the rule in the prompts only, or deciding later.
- Decided: the smoke run renders the unmodified file once more under `America/New_York` and requires the picture to match the UTC one; a file that follows the UTC rules passes (checked on `line-basic` repaired by those rules). He picked the recommended option without a note.
- Where: #19892
