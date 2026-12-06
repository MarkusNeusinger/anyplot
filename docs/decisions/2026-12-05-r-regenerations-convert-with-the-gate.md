# R regenerations convert their data code from the pull request in which the gate counts the conversion

- Date: 2026-12-05
- Proposed: the generator's rule that a regeneration in R keeps its working data code could change at once, change in the same pull request in which the regen gate checks and counts R conversions, or stay, with conversions only through targeted R block runs with a change request. 305 of the 325 R files failed the static form check, and until the gate had an R path, a conversion with an unchanged picture would have been kept as no improvement.
- Decided: change the rule together with the gate and the workflows, so no stretch of time has R conversions that nothing checks or counts. He picked it on the decision page without a note. On 2026-12-06 he also agreed that the generator runs the R form check and the R smoke run as its own self-check, as it does for Python.
- Where: #18699
