### Changed

- **CI runs the R smoke run's tests on the pipeline's R.** The unit test job
  installs R, its packages and readr through `.github/actions/setup-r`, whose
  new `readr` input installs readr from the same snapshot, and sets
  `ANYPLOT_REQUIRE_R=1`, so a missing R fails these tests instead of skipping
  them. This adds about 45 seconds to the job.
