### Fixed

- **The form check's palette rule accepts the Imprint ramps.** In all four
  checkers (Python, R, Julia, JavaScript), rule 5 failed a file whose spec has
  a required colour role unless it used the 8-entry categorical palette, so a
  file that colours by value or puts ordered groups (months, doses) on steps of
  one ramp failed, as the style guide asks for exactly that. Rule 5 now passes
  a read of an Imprint ramp (`SEQ_MARKS`, `imprint_div`, `t.seqMarks`, ...) as
  well as of the palette, and no longer counts a palette that is declared but
  never read. The message no longer claims which role colours the marks. Nine
  live files go from fail to pass; one Python file that only declared the
  palette now fails. Checker versions: Python 3, R, Julia and JavaScript 2.
