# The Julia checks count in the regen gate as soon as the workflows run them, with a judged pilot as the test

- Date: 2026-12-08
- Proposed: as for R, the workflows could stage Julia records for a while before the gate lets them open the adapt route, or the Julia records could count from the first run, with a judged pilot (one pair alone, then about ten) as the test.
- Decided: Julia counts right after the workflow change, with no record-only phase, as R did; the pilot is the probe. The review-free path stays off, so every Julia regeneration is still reviewed. He gave no reason of his own beyond following R.
- Where: #19263
