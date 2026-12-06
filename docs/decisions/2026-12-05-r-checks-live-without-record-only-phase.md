# The R checks count in the regen gate as soon as the workflows run them, with a judged pilot as the test

- Date: 2026-12-05
- Proposed: the rollout of `docs/concepts/adaptable-code.md` ran Python record-only first, so the workflows would stage R records for a while before the gate let them open the adapt route. Alternatively the R records could count from the first run, with a small judged pilot of about ten R pairs as the test.
- Decided: R counts right after the workflow change, with no record-only phase, and the pilot of about ten judged R pairs is the probe. The review-free path stays off, so every R regeneration is still reviewed. He gave no reason of his own; the agent's reading is that he wanted R regenerations to start within days, which a record-only phase would have delayed.
- Where: #18699
