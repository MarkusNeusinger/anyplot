# A map on an excluded tile source never merges, and leaving one outweighs a small regression

- Date: 2026-12-22
- Proposed: the first three regenerations for the new map sources showed two gaps. One new file still loaded Esri's
  tiles and merged, because the ban stood only in the prompt. Another moved to the allowed tiles and scored 85 against
  78, and the gate kept the old file because the new map was a little smaller. The proposal was a check in code, and an
  exception in the gate for a file that replaces an excluded source.
- Decided: build both. A new file that loads tiles from an excluded source must be fixed or doesn't merge. When a new
  version replaces such a source, a listed regression no longer keeps the old one, as long as the score doesn't drop.
- Where: #22965; the two regenerations are #22933 and #22931
