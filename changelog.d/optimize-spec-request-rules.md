### Changed

- **Change requests are tried out before they are sent.** The `optimize-spec`
  skill now draws each requested result, or works out the free space for it,
  before it asks for a new picture. A request that changes a text says which
  words stay, and one that adds text or moves points and regions says that
  every label stays clear of points and lines. Four of 15 new Ashby charts had been refused because a
  label sat on a line, while all seven treemap requests that were tried first
  led to a better picture. (#23457)
