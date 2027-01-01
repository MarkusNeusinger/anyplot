### Fixed

- **The agent chat keeps the header of a table whose first rows are mostly empty.** Actuals
  followed by a forecast, or a hierarchy whose root has no value, lost their header and their
  first rows: the last of those rows became the header, and everything above it was left out as
  notes. The chat now looks past such rows to the line that names the value columns, so every
  row stays in the plot. A title above the header and a line before a blank line stay notes.
  (#26278)
