# The chat accepts contourpy, after a walk of its functions

- Date: 2026-12-17
- Proposed: nine catalogue files compute their contour lines with the Python package contourpy, and the chat
  refused every one of them, because contourpy was not among the packages its plot code may import. Five of them had
  no other reason to be refused. The proposal was to walk contourpy's functions for anything that writes files, runs
  code or programs, imports by name or fetches, and to admit what the files use while refusing the rest.
- Decided: admit contourpy to the chat's plot code after that walk, in line with the decision that no spec stays
  out of the chat (`docs/decisions/2026-12-03-no-spec-left-out-of-the-chat.md`). He overrode the recommendation, which was to regenerate the files without contourpy, and gave no reason beyond the pick.
- Where: #22650
