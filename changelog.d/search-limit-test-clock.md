### Fixed

- **The tests of the search limit no longer depend on the clock.** The limit counts whole minutes, so a test run that crossed the turn of a minute started a second count and failed although nothing was wrong. The tests now stay within one minute; the limit itself is unchanged (#24106).
