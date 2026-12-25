### Changed

- **A requested change to the interactive page merges when the picture stays the same.** The regen gate kept a
  regeneration whose change request the review confirmed, whose two renders had not one changed pixel, and whose
  review listed the fix under a criterion that carries nothing, such as a legend click that no longer hides a line. In
  the last 400 kept regenerations that happened 2 times. The change-request path now stays open when the old and the
  new code draw the same picture in both themes; regressions, the score tolerance, the criterion floor, and the line
  bound apply as before. The weekly regeneration review no longer reports a merge without a carrier as a gate bug when
  its reason code names the path that carried it. (#23865)
