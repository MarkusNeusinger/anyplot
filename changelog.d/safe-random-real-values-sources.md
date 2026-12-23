### Changed

- **A spec names a source only for something it owes to it.** The spec template and the
  spec-create workflow now know the `sources` block, ask for the original work behind a number, a
  convention, or an idea, and keep links out of the specification text, where the site shows them
  as plain text. A common chart type names no source. (#23295)
- **Named items take real values where the spec says so.** The generator's rule that welcomed
  invented numbers beside real technical names now makes an exception for charts whose message is
  where a known item lies, such as a material property chart. (#23295)

### Fixed

- **The JavaScript prompts now name a random generator that stays exact.** They asked for "a tiny
  fixed-seed LCG" without a safe one. The common multiplier 1103515245 leaves the range in which
  JavaScript counts exactly, and after some thousand draws the sequence is caught in a loop, for most
  seeds of 419 or 10,466 numbers, so in a large sample hundreds of points land on the same spot. The
  prompts now give a generator that stays exact and the reason. (#23295)
- **The generator is told not to clip random values to a limit.** Clipping put every outlier on the
  limit itself and drew a peak the subject does not have; new examples draw from a distribution that
  stays inside the bound, or draw again. (#23295)
