### Added

- **A new plot type is checked as a whole before the next one starts.** Each AI
  review sees one library, so nobody compared the 15 pictures of a new plot
  type. `check_spec.py` now collects the code, reviews and live renders into one
  directory with a contact sheet per theme, and `check_spec.js` lets three
  reviewers look at the pictures, one recompute the numbers, and one try to
  refute what they found. In its first use on 15 weekly timetables it confirmed
  defects in four that had merged at 84 to 88 points.
