# The picture, the code and the score of a plot always belong together

- Date: 2026-12-25
- Proposed: a check of every plot found that no live picture was older than its code, but it could compare only the times, not the contents. Two ways to close that were on the table: leave it at the times, or store a fingerprint of the code with every picture and compare it with the code on `main` once a week.
- Decided: picture, code and score have to fit together for everyone who uses the site, always; so every picture carries the fingerprint of its code, and a weekly check raises an alarm when the two differ.
- Where: #23951, `docs/workflows/overview.md`
