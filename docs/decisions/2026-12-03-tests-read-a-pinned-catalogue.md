# The unit tests read a pinned catalogue

- Date: 2026-12-03
- Proposed: regenerations of the Python run and of the nightly pipeline had broken unit tests twice in one week,
  each time seen only on the next unrelated code pull request, because a merge that changes only plot files runs
  no tests. The R, Julia and JavaScript catalogues were about to be regenerated in blocks of about 200 files.
- Decided: adapt the failing tests to the new files, then pin them, so that the next regeneration cannot make them
  fail again. Tests that read plot implementations or metadata read them at one fixed commit; moving that commit is
  a deliberate pull request of its own.
- Where: #17236
