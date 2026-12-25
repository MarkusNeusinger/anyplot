### Changed

- **A requested change to the interactive page merges when the picture stays the same.** The regen gate kept a
  regeneration whose change request the review confirmed, whose two renders had not one changed pixel, and whose
  review listed the fix under a criterion that carries nothing, such as a legend click that no longer hides a line. In
  the last 400 kept regenerations that happened 3 times. The change-request path now stays open when both themes'
  renders are identical; regressions, the score tolerance, the criterion floor, and the line bound apply as before.
  ([#23865](https://github.com/MarkusNeusinger/anyplot/pull/23865))
