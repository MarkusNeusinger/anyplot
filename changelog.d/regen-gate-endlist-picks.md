### Changed

- **Regen gate: 30 more lines for a conversion to the adaptable-code form.**
  When the predecessor fails the form check, the adapt route and the form
  path allow max(1.25 × prev, prev + 15) + 30 lines, because the form's
  overhead (the Data block, the role constants, the markers) is fixed; two
  recorded Highcharts conversions (107 to 138 and 59 to 83 lines) now pass.
  The change-request path keeps the old bound.
- **Regen gate: identical renders outweigh the review's change flags.** On
  the adapt route, whose two renders differ in at most 0.50 % of their
  pixels, the review's `scenario_changed` and `encodings_added` no longer
  block the merge, on a `-basic` spec too; above the bound nothing changes,
  and a regression the review lists still blocks.
- **A kept repair round stores its keep note.** A note-only write-back
  (`regen_writeback.py apply --note-only`, gate record `writeback: note`)
  sets `review.last_kept` alone, so the pair's next regeneration reads why
  the repair round was kept; impl-merge's check refuses any other change.
  No re-score is written, retries are unchanged, and no second round is
  dispatched. The workflow step is unverified until a real kept repair
  round runs.
