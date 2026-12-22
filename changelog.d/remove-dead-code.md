### Fixed

- **The performance runbook no longer tells you to shrink the database.** `docs/reference/performance.md` still gave
  two "upgrade" commands from March 2026, which would today move the database from its dedicated vCPU to a shared one;
  both are gone, and the tier comparison is marked as history. The runbook's log queries and the project guide now name
  the deployed services, `anyplot-api` and `anyplot-app`, instead of two names that were never deployed.
