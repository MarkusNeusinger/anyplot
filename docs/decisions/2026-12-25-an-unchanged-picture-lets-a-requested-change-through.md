# An unchanged picture lets a requested change through

- Date: 2026-12-25
- Proposed: the regen gate kept the live version when a change request had fixed only the interactive page, such as a legend click, and the review listed that fix under a criterion that carries nothing. In the last 400 kept regenerations this happened 2 times on two identical pictures.
- Decided: where the old and the new code draw the same picture to the pixel in both themes, such a listed improvement no longer closes the change-request path; every other condition stays. This widens the narrow path he chose on 2026-12-05 (`docs/decisions/2026-12-04-better-code-counts-as-an-improvement.md`) by this one case. He agreed, and added a standard the same day: for the users of the site, the picture, the code, and the score must always belong together. A merge on the path replaces all three at once.
- Where: #23865
