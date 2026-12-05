# Other languages get the form tools before their regenerations, R first

- Date: 2026-12-05
- Proposed: the Python regeneration run was steered by the static form check, the smoke run, the readiness scan and the regeneration gate's code paths, and all four work on Python files only. Asked whether the catalogue was ready for another language, the session answered that it was not and offered how to go on: build these tools for one language first and reuse the pattern for the others, and who builds and who reviews them.
- Decided: tools first, with R as the pilot and Julia and JavaScript after it on the same pattern, while the remaining Python work runs alongside. The static R check is built by Gemini in his interactive session from a brief, and a separate Claude session reviews it and follows it to the merge; the gate, the workflows and the generator rule for R follow in later pull requests.
- Where: #18604
