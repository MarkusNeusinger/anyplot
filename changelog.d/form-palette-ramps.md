### Fixed

- **The form check's palette rule accepts the Imprint ramps.** In all four
  checkers (Python, R, Julia, JavaScript), rule 5 failed a file whose spec has
  a required colour role unless it used the 8-entry categorical palette, so a
  file that colours by value or puts ordered groups (months, doses) on steps of
  one ramp failed, as the style guide asks for exactly that. Rule 5 now passes
  a read of an Imprint ramp (`SEQ_MARKS`, `imprint_div`, `t.seqMarks`, ...) as
  well as of the palette, and no longer counts a palette that is declared but
  never read, aliased but never used, or only counted (`len(IMPRINT)`,
  `t.palette.length`). The message no longer claims which role colours the
  marks. Nine live files go from fail to pass; two Python files that only
  declared the palette now fail. Checker versions: Python 3, R, Julia and JavaScript 2.
- **The JavaScript form check refuses timestamps with a UTC offset.** A record
  date is `YYYY-MM-DD` or a UTC timestamp ending in `Z`, as the convention and
  the smoke probe read it; an offset such as `+02:00` passed the check before.
- **The JavaScript and R smoke runs parse on the calling thread.** The run
  form of every perturbed table is built before the worker pool starts, so
  tree-sitter never parses on a pool thread; the pool only runs Node or
  Rscript. A new test also pins the page setup `probe.mjs` copies from
  `render.mjs` (canvas sizes, theme tokens, bundles, page options).
