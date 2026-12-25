### Fixed

- **The validator's timing tests no longer fail by chance.** Seven tests held the CPU time of the whole test process to
  a limit of 0.5 to 3 seconds, and a full garbage collection late in a long run takes about a second of its own: a pull
  request that changed only spec text failed at 1.18 seconds on a case that takes 0.08. All of them now measure the way
  the catalogue test already did, the test's own thread with the collector paused, through one shared helper. The limits
  stay as they were. (#23945)
