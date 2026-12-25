### Added

- **Every newly promoted picture carries the fingerprint of its code, and a
  weekly check compares the two.** `impl-merge.yml` reads the code hash that the
  review already relied on and sets it on every picture it promotes, as metadata
  that a request for the picture answers with. `render-match-check.yml` asks for
  both theme PNGs of all implementations every Monday, without a login, and
  compares the hash with the file on `main`. A picture made from other code, or
  a missing one, opens one issue with the command that gives the pair new
  pictures; the next clean run closes it. The hash sits on the picture and not
  beside it, so one that somebody uploads by hand reads as unknown, never as a
  match. Pictures promoted before this change carry none and count as unknown
  until their pair's next merge; one that is still older than that merge raises
  the alarm too. (#23951)

### Fixed

- **A repeated merge run can no longer publish the pictures of another run.**
  Staging holds one set of renders per spec and library. A merge workflow that
  was started again for a merged pull request promoted whatever lay there, also
  the renders of a later regeneration that the gate had refused. The promotion
  now compares the staged code hash with the file on `main` first. When they
  differ, it publishes and deletes nothing, and a comment on the pull request
  says what to do. (#23951)
