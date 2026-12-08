# A Julia file passes only with the smoke run, as in Python and R

- Date: 2026-12-07
- Proposed: the static Julia form check (#19123) gave Julia files a form status. Two ways were open for the adaptability status the regeneration gate reads: let a static pass count on its own, or build a perturbation smoke run for Julia first, as Python has and as R got (#18673), at the cost of Julia's start-up time.
- Decided: a Julia `pass` needs both the static check and the smoke run. His reason: so that we are sure everything fits. The smoke run runs every table of a file in one Julia process, because a fresh Julia process takes 11 to 19 seconds per render while a further render in the same process takes well under a second; that design was the session's, measured before it was built.
- Where: #19251
