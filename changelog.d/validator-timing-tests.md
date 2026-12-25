### Fixed

- **The timing tests of the agents package no longer fail by chance.** Twelve tests held their code to a limit of 0.5 to
  3 seconds with a clock that also counts other work: seven the CPU time of the whole test process, where a full garbage
  collection in a run of the whole suite takes up to a second, and five the wall clock, which goes on while a busy
  runner stalls. A pull request that changed only spec text failed at 1.18 seconds on a case that takes 0.08. All twelve
  now measure the way the catalogue test already did, the test's own thread with the collector paused, through one
  shared helper. The limits stay as they were. (#23945)
