# The interactive page of a plot has to work, not only look like it

- Date: 2026-12-30
- Proposed: some interactive pages had hover texts that name a wrong value or show a placeholder, and the question was whether repairing them is worth it.
- Decided: it is, because people open the interactive view and run the code themselves, so its features have to work and not only look as if they did; he suspected that tests for this were missing. A check now tries every new page in a browser before its pull request opens.
- Where: #24780, `automation/scripts/page_check.mjs`
