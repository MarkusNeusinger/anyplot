### Added

- **Every live picture carries the fingerprint of its code, and a weekly check
  compares the two.** `impl-merge.yml` reads the code hash that the review
  already relied on and sets it on every picture it promotes, as metadata that
  each request for the picture answers with. `render-match-check.yml` asks for
  both theme PNGs of all implementations every Monday, without a login, and
  compares the hash with the file on `main`. A picture made from other code, or
  none at all, opens one issue with the command that renders the pair again;
  the next clean run closes it. The hash sits on the picture and not beside it,
  so a picture that gets there any other way reads as unknown, never as a
  match. That holds at first for every picture promoted before this change.
