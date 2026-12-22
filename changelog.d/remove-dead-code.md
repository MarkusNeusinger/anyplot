### Fixed

- **The performance runbook no longer tells you to shrink the database.** `docs/reference/performance.md` still gave
  two "upgrade" commands from March 2026, which would today move the database from its dedicated vCPU to a shared one;
  both are gone, and the tier comparison is marked as history. The runbook's log queries and the project guide now name
  the deployed services, `anyplot-api` and `anyplot-app`, instead of two names that were never deployed.

### Removed

- **The branch and label helpers that no workflow ever called.** `workflow_utils.py`, `label_manager.py`, and
  `workflow_cli.py` under `automation/scripts/` are gone, with their 88 tests, the label sets and score bands in
  `core/constants.py` that only they read, and their documentation. The project guide told agents to sync the labels
  with a command that did nothing and reported success; the workflows set the labels themselves.
