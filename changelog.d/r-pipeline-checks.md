### Changed

- **The pipeline runs the adaptable-code checks on R files.** impl-generate
  prepares the R form check and the R smoke run in a venv of the new
  `r-checks` dependency group, pinned by `uv.lock`, and the generator runs
  them as its Step 3c self-check, as it does for Python. After the session,
  impl-generate runs the smoke run and, on a regeneration, the render pair
  from a fresh copy of the workflow's ref. impl-review runs the form check
  itself in a venv with only the two pinned tree-sitter packages, so the regen
  gate gets R records and an identical R conversion can open the adapt route.
  R regenerations now convert their data code, as Python ones do; Julia and
  JavaScript keep theirs. Every R regeneration is still reviewed, because the
  review-free path stays off (#18699).
- **CI runs the R smoke run's tests on the pipeline's R.** The unit test job
  installs R, its packages and readr through `.github/actions/setup-r`, whose
  new `readr` input installs readr from the same snapshot, and sets
  `ANYPLOT_REQUIRE_R=1`, so a missing R fails these tests instead of skipping
  them. This adds about 50 seconds to the job (#18699).
