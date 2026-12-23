### Fixed

- **The performance runbook no longer tells you to shrink the database.** `docs/reference/performance.md` still gave
  two "upgrade" commands from March 2026, which would today move the database from its dedicated vCPU to a shared one;
  both are gone, and the tier comparison is marked as history. The runbook's log queries and the project guide now name
  the deployed services, `anyplot-api` and `anyplot-app`, instead of two names that were never deployed (#23001).

### Removed

- **The branch and label helpers that no workflow ever called.** `workflow_utils.py`, `label_manager.py`, and
  `workflow_cli.py` under `automation/scripts/` are gone, with their 88 tests, the label sets and score bands in
  `core/constants.py` that only they read, and their documentation. The project guide told agents to sync the labels
  with a command that did nothing and reported success; the workflows set the labels themselves (#23001).
- **Twelve finished one-off scripts under `scripts/`.** Ten could no longer do their job: they looked for `plots/`
  outside the repository, for metadata in an older layout, or for the bucket and the domain from before the rebrand.
  Two still ran, the one-time recoloring to the imprint palette and a catalog generator, but nothing called them.
  `docs/reference/repository.md` now lists what is there and names the two scripts that CI and the deploys run. Git
  history keeps the deleted ones (#23001).
- **Settings nobody reads, and Python code that only its own tests called.** `core/config.py` loses 15 settings,
  among them a second copy of the database variables, which `core/database/connection.py` reads itself; `GCS_BUCKET`
  goes from the deploy, the sync workflow, and `.env.example`, because no code ever read it. Response models, cache
  and repository helpers, a header strip and layout constants in `core/images.py`, one of the two PNG checks in
  `core/canvas.py`, eight unread names, and nine unused parameters go too. No request, page, or render changes (#23001).
- **The second copy of the newest audit report.** `agentic/audits/latest.md` repeated the dated report byte for byte,
  so every search found each finding twice. `/audit` no longer writes it; the date in the file name says which report
  is the newest (#23001).
- **Frontend helpers that only their own tests used.** The tooltip ID module, three shortcuts for the plot type on the
  map page, the language parser in `routes/paths.ts`, `fuzzySearch()`, and an unused response type are gone. The tests
  of the map shortcuts now call the functions the page itself uses. The built site is byte for byte the same (#23001).
