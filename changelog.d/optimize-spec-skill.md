### Added

- **A skill that improves one published plot type as a whole.** `/optimize-spec`
  takes one spec, checks the text and the pictures of all 15 libraries, compares
  them with real sources of the field on the web, and sorts what it finds by
  cause: the spec, one implementation, or the rubric. It shows one list and
  stops. After a yes it changes the spec text first and then regenerates only
  the picked pictures, because a picture is graded against the text and can't
  win against a rule nobody wrote down. `optimize_spec.js` holds the agents,
  `regenerate.sh` the targeted runs; the defect check is the one that
  `/audit-catalogue` already has.
