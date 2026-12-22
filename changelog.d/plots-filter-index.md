### Changed

- **`/plots/filter` refuses a request with more than 30 filter groups.** Every filter parameter with a value is one
  group, and a plot has to match all of them. A plot carries about 20 values over all categories, so a gallery filter of
  that length finds next to nothing. Such a request now gets a `400`, which keeps the work for one request bounded
  (#22998).

### Fixed

- **A new filter in the gallery no longer loads the whole catalogue from the database.** `/plots/filter` cached one
  answer per filter, so the first use of every combination read all specs again. The API now caches the catalogue once
  as an index of plain values, computes each filter from it in memory, and refreshes it in the background once it is an
  hour old. The answers are the same: 492 filter requests over the metadata of the whole catalogue gave byte-equal
  bodies before and after (#22998).
- **The menu of a filter chip shows the values and counts of its own category.** The page reads the counts by the
  position of the chip, but two visitors who picked the same filters in a different order shared one cached answer, so
  the second one could find libraries in the plot-type menu. The counts now follow the order of the request (#22998).
- **Requests that find the same stale answer at the same moment start one refresh together.** The API cache noticed a
  running refresh only once its task had started, so each of these requests scheduled a refresh of its own, and all of
  them ran one after another. `api/cache.py` now marks the refresh when it is scheduled (#22998).
- **A refresh that started before a database sync no longer brings the old catalogue back.** The sync ends by clearing
  the API cache. A refresh or a first load that was still running at that moment stored the old data in the empty cache
  as a fresh answer, which then stayed for at least an hour. It now stores nothing, and the next request loads the new
  data (#22998).
- **The MCP tools that list the catalogue no longer load it from the database for every call.** `list_specs`,
  `get_tag_values`, and a `search_specs_by_tags` call without a spec-level filter now answer from the same cached index
  as `/plots/filter`. For the same catalogue the answers are the same: 236 calls to all six tools over the whole
  catalogue gave byte-equal bodies before and after. A change to the catalogue shows in these answers once the database
  sync has cleared the cache, or after the hourly refresh if that clear fails (#22998).
