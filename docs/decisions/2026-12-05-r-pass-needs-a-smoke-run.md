# An R implementation passes the adaptable-code checks only with a smoke run, as a Python one does

- Date: 2026-12-05
- Proposed: after the static form check for R merged as a report, the R status could count a static pass alone, the gate could wait for an R perturbation smoke run, or the static status could count at once and the smoke run follow later. In blocks 7 and 8 of the Python regeneration run, 36 of 536 gate records whose code passed the static check failed the smoke run (6.7 %), on 29 pairs in 21 specs.
- Decided: build the R smoke run first, so an R file's pass needs both the static check and the smoke run, as in Python. He picked it on the decision page without a note.
- Where: #18673
