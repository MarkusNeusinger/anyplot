### Changed

- **Maps in every library may show real coastlines and borders.** The map rule
  in `prompts/plot-generator.md` kept boundaries out of files that cannot load
  them, so JavaScript maps drew invented or half-remembered coastlines. Such a
  file now carries simplified outlines from Natural Earth or the US Census
  Bureau, both in the public domain, and names the source in a comment. Map
  tiles stay out of JavaScript (#24741).
