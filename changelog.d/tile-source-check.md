### Added

- **A map that loads tiles from an excluded provider no longer reaches the catalogue.** The contract check has a new
  rule, `tile-source`, which finds OpenStreetMap, CARTO, Esri, Stamen/Stadia, Mapbox, and Google tiles by host, by
  built-in style or provider name, and as lets-plot's default. The generator must fix such a line, the regen gate keeps
  the live file (`tile_source`), and a first implementation goes to repair whatever its score. Until now the ban stood
  only in the prompt, and a pilot regeneration merged with Esri's tiles. (#22965)

### Changed

- **A map that moves to an allowed tile source replaces the live one unless its score drops.** Regressions the review
  lists, a missing defect fix, or one lower criterion no longer keep a live file on an excluded provider
  (`tile_source_swap`). The first pilot scored 85 against 78 and was kept out because its map was a little smaller.
  (#22965)
