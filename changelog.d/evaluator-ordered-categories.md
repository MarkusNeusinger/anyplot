### Fixed

- **The local plot evaluator scores ordered categories and raw column names like the review does.** The
  short criteria table in `prompts/quality-evaluator.md`, which only `scripts/evaluate-plot.py` reads, asked
  every first series for the brand green and accepted a column identifier as an axis title. It now names the
  exception for ordered categories (steps of one Imprint ramp) and caps a raw column identifier at one point,
  as `prompts/quality-criteria.md` does. (#24998)
- **Two chat tests no longer fail at random.** They checked the focus of the all-libraries panel as soon as
  the panel was in the DOM, but an effect moves the focus a moment later. Both now wait for it. (#24998)
