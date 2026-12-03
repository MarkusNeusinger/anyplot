### Changed

- **The unit tests read the plot catalogue as of a fixed commit.** The tests
  that check the chat's code handling against every catalogue file, and the
  others that read plot implementations or their metadata, now read `plots/`
  at the commit pinned in `tests/catalogue_pin.py` instead of the working
  tree. The pipeline merges regenerated plots without running the unit tests,
  so a regeneration could leave a test red that only the next code pull
  request found, which happened twice in one week; the regenerations of the
  R, Julia and JavaScript plots in blocks of about 200 files would have done
  it again. Tests that read only specification files still read the working
  tree, because a specification change runs the tests; a plot snapshot that
  the chat's tests build comes from the pin whole, its specification text
  included. Moving the pin is a deliberate pull request of its own
  (`docs/development.md`, "Re-pin the catalogue"). (#17236)
