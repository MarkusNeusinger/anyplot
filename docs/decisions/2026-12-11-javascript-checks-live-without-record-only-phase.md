# The JavaScript checks count in the regen gate as soon as the workflows run them, with a judged pilot as the test

- Date: 2026-12-11
- Proposed: as for R and Julia, the workflows could stage JavaScript records for a while before the gate lets them open the adapt route, or the JavaScript records could count from the first run, with a judged pilot as the test.
- Decided: JavaScript counts right after the workflow change, with no record-only phase, as R and Julia did; the pilot is the probe. The review-free path stays off, so every JavaScript regeneration is still reviewed. It carried over on the decision page of 2026-12-11, which said R's and Julia's choices hold unless he notes otherwise; he noted nothing against it, picked the review-free switch off there, and confirmed it explicitly on 2026-12-12. He gave no reason of his own.
- Where: #19893
