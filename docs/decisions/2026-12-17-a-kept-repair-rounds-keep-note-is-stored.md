# A kept repair round's keep note is stored for the pair's next regeneration

- Date: 2026-12-17
- Proposed: a kept follow-up (repair round) stored no keep note, because a follow-up never writes back its re-score and the note travelled only with that write-back; so the pair's next regular regeneration could repeat the mistake the repair round was kept for.
- Decided: the kept repair round's keep note is stored where the pair's next regeneration reads it, as a kept first round's note is; a change in where the note is stored was allowed. His reason: so a lesson is not lost. Source: his pick on the end-list decision page. This amends the decision of 2026-11-26, which stored the note only together with the re-score a keep writes back. "A follow-up is never followed up" stays: no second round is dispatched, the re-score is still not written back, and a kept retry is unchanged. The shape was settled in the session that built it: a note-only write-back PR that sets `review.last_kept` alone, which impl-merge merges only when nothing else in the pair's files changed. The workflow step is unverified until a real kept repair round runs.
- Where: `automation/scripts/regen_writeback.py`
