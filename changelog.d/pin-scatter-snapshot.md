### Fixed

- **The agents tests read a pinned scatter-basic file instead of the live catalogue.** The runtime tests script the adapter's edits against `scatter-basic/matplotlib`, and the regeneration of that file broke 233 of them: a merge that touches only `plots/` runs no unit tests, so `main` stayed green while every code pull request failed "Run Tests". The fixture case `scatter-basic-matplotlib` now carries a `snapshot.json` of the June version, and `tests/unit/agents/conftest.py` makes every agents test read a pair's pinned snapshot where its case pins one. (#16773)
