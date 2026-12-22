### Changed

- **A new spec is read a second time before its PR opens** — spec-create now
  rereads the finished text against the style guide, the review rubric, and
  itself, and then as two people who draw the plot without talking to each
  other. Where both could be right with different pictures, it adds the half
  sentence that decides it. 13 of the last 23 specs needed such a correction by
  hand. (#22989)

### Fixed

- **An approved spec no longer stays open when another merge lands at the same
  moment** — GitHub turns auto-merge off in that case, and the merge job only
  waited and then gave up. It now turns auto-merge on again for the verified
  head. (#22989)
- **The form for a new plot type says what the `approved` label does** — it
  merges the specification, and the implementations follow in a separate run.
  (#22989)
