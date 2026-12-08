# The Julia checks' tests run with Julia in a CI job of their own, only when a change touches them

- Date: 2026-12-08
- Proposed: the Julia smoke run's execution tests need Julia, which takes about 200 seconds of tests and, on a cold cache, about 7.5 minutes of precompiling. They could run in every pull request's unit job, as R's do (about 44 seconds there), in a job of their own that runs only when a change touches the Julia checks, or not in CI at all.
- Decided: a job of its own, only on Julia paths, so a Julia change is tested with real Julia and other pull requests pay nothing for it.
- Where: #19263
