### Fixed

- **A picture with a filled color field no longer breaks its own generation.**
  The step that shrinks a PNG allows 256 colors and gives up when they can't
  keep the wanted quality. That ended the whole run after the plot was already
  drawn, so such a color diagram could never be published. The picture is now
  kept as it is, and the tests in CI run against the real program. (#24781)
