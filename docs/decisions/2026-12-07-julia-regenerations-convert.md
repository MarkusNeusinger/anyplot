# Julia regenerations convert their data code, as Python and R ones do

- Date: 2026-12-07
- Proposed: with the static Julia check (#19123), the Julia gate path (#19244) and the Julia smoke run (#19251) built, the generator's rule that a Julia regeneration keeps its working data code could change, or stay, with conversions only through targeted runs. 303 of the 325 Julia files failed the static form check, and all four table files that passed it failed the smoke run.
- Decided: Julia regenerations convert, and a run over every Julia implementation brings the catalogue into the reusable form wherever it is needed, with a second attempt for pairs the first leaves unconverted and a list for later of those that will not convert for other reasons. His reason: that at the end everything is in the new form wherever needed. The rule changes together with the workflows that check and count the conversions.
- Where: #19263
