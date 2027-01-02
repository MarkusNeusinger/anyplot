### Changed

- **The end-to-end tests use only the database in `TEST_DATABASE_URL`.** Without
  it they derived one from `DATABASE_URL`: the `test` database on the same
  server, which on a developer's machine is the production instance. Now they
  are skipped, and the local recipe is a throwaway container
  (`docs/development.md`, "Running tests"). CI already worked that way. (#26052)

### Fixed

- **The test suite stays away from the production database.** A shell or a
  `.env` that names production reached the tests too, and several unit tests
  that patch no database read from it and stayed green.
  `tests/production_guard.py` runs before every other import of the suite and
  empties the database variables and the secrets and service addresses of
  `core/config.py`; emptied, not deleted, because `.env` fills a gap again. It
  also refuses every connection except to a server the test process started
  itself, and fails the test that tried, even when the code catches the error.
  The image tests, which tried to download the brand font from Cloud Storage,
  draw with the fallback font. (#26052)
