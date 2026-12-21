# Map tiles come only from public-domain sources

- Date: 2026-12-21
- Proposed: on 2026-11-09 he had ruled out network tiles and allowed only Natural Earth geometry, but the rule never
  reached the repository, and the spec for maps on tiles kept asking for OpenStreetMap, Stamen, and CARTO. The
  proposal was to keep that rule and make an exception for this one spec.
- Decided: if a reputable source of freely usable maps exists, allow it for every map and rebuild the maps that need
  it; if none exists, drop network tiles and rework the spec. Two sources met the condition: USGS The National Map
  ("free and in the public domain") and NASA GIBS (open NASA data, with programmatic access documented). Natural Earth
  stays the source for boundaries. OpenStreetMap's own tile server, CARTO, and Esri are out, because their terms bar
  automated rendering or ask for a key or an account.
- Where: #22842
