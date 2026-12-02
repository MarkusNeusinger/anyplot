### Fixed

- **A plot draws every row of the table it gets.** Some files drew only every
  fifteenth row, the last 120 rows or a random fifteen per group, or started
  an indicator chart after its lookback. Nobody notices on the example, whose
  size the file chose itself, but a user's own rows went missing. The
  convention for adaptable code now says that the plot code leaves no row
  out, with the exceptions: what the spec itself lets the plot leave out, and a
  thinning that comes from the row count and keeps the peaks. The chat's adapter had the rule
  already and still kept a step the file brought, so the rule belongs where
  the files are written. New and regenerated files follow it; existing files
  change on their next regeneration.
