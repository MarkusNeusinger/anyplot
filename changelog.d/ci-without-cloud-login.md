### Changed

- **The database tests in CI fail when their database is missing.** "Run E2E
  Tests" sets `ANYPLOT_REQUIRE_POSTGRES=1`, and `tests/e2e/conftest.py` then
  fails a test it would skip on a developer's machine. Before, an unreachable
  database skipped all 20 tests and the required check stayed green. The job
  now also runs for Dependabot pull requests, which it skipped, so an update
  that breaks PostgreSQL access turns red before the merge (#23000).

### Security

- **CI tests run without production credentials.** No job in `ci-tests.yml` has
  a Google Cloud login or a database secret, whoever opened the pull request:
  the end-to-end tests run against a throwaway PostgreSQL 18 container, as the
  migration check does, instead of the production instance's `test` database.
  Before, a list of authors decided whose code ran next to the login, and such
  a list has to be right for every author still to come. The renderer image
  job in `ci-image.yml`, the only `ci-*.yml` job that can ask for a cloud
  login, no longer starts for pull requests by `claude[bot]`, and a push starts
  both workflows on `main` only. Tests hold each of these (#23000).
