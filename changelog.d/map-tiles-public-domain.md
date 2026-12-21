### Changed

- **Maps load tiles only from public-domain sources.** The generator prompt names the allowed services, USGS The
  National Map and NASA GIBS, with their URL, coverage, and credit line, next to Natural Earth for boundaries. It
  rules out OpenStreetMap's tile server, CARTO, Esri, and the built-in map styles that load them, because their terms
  bar automated rendering or ask for a key or an account. The spec map-tile-background asked for exactly those
  providers and now asks for the allowed ones. (#22842)

### Fixed

- **A comment in the generation workflow no longer promises a test that can't run.** A dispatch from a feature branch
  can smoke-test prompt changes, but not changes to a workflow that runs Claude: the action refused to start when the
  workflow file differed from the copy on the default branch. The workflow overview says the same. (#22842)
