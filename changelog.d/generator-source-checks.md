### Added

- **The generator's contract self-check finds four more defects in the
  source.** `contract_check.py` gains `small-text` (a font size clearly below
  the library's tick-label size), `unused-name` (a top-level name that is never
  read) and `drawing-functions` (more than 40 lines of drawing inside a
  JavaScript file's named functions), and `retired-ramp` also finds the
  JavaScript tokens `t.seq` and `t.div`. They come from the defects the review
  named most often in the 166 versions `daily-regen` produced in December; on
  those versions, the rules find 18 of 20 small texts, 4 of 8 cases of dead
  code and 10 of 14 drawings held in functions. An unused name and a retired
  token must be fixed. The other two are advisory, because the rubric judges a
  size by how it reads and sets no limit on length. (#25763)

### Changed

- **The prompts lose 351 words that the checks or the library guides already
  carry.** The warning about `t.seq` and `t.div` stood in five JavaScript
  guides and in the style guide, which keeps it. The style guide's explanation
  of why each library needs another number for the same text size is gone; the
  table with the numbers and the bokeh and pygal guides' own unit notes stay.
  (#25763)
