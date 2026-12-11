# The JavaScript checks' tests run with Node and Chromium in a CI job of their own, only when a change touches them

- Date: 2026-12-11
- Proposed: the JavaScript smoke run's execution tests need Node and Playwright's Chromium, which the unit job does not install. They could run in every pull request's unit job, in a job of their own that runs only when a change touches the JavaScript checks, as Julia's do, or not in CI at all.
- Decided: a job of its own, only on JavaScript check paths, as for Julia. He gave no reason beyond following Julia.
- Where: `.github/workflows/ci-tests.yml`
