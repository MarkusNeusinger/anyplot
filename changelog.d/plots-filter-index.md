### Changed

- **`/plots/filter` refuses a request with more than 30 filter groups.** Every filter parameter with a value is one
  group, and a plot has to match all of them. A plot carries about 20 values over all categories, so a gallery filter of
  that length finds next to nothing. Such a request now gets a `400`, which keeps the work for one request bounded.

### Fixed

- **A new filter in the gallery no longer loads the whole catalogue from the database.** `/plots/filter` cached one
  answer per filter, so the first use of every combination read all specs again. The API now caches the catalogue once
  as an index of plain values, computes each filter from it in memory, and refreshes it in the background once it is an
  hour old. The answers are the same: 492 filter requests over the metadata of the whole catalogue gave byte-equal
  bodies before and after.
- **The menu of a filter chip shows the values and counts of its own category.** The page reads the counts by the
  position of the chip, but two visitors who picked the same filters in a different order shared one cached answer, so
  the second one could find libraries in the plot-type menu. The counts now follow the order of the request.
