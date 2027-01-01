# A recurring generator defect becomes a check before it becomes a prompt line

- Date: 2027-01-01
- Proposed: a list of the defects that the review named in the 166 versions `daily-regen` produced in December, each
  with a way to prevent it: a check in code, a change of the spec, or a line in a prompt. Four of them could be read
  from the source: text set too small, a retired color ramp, code nobody uses, and drawing hidden in long functions.
- Decided: build these four as checks in one pull request, and delete the prompt text they make redundant. The rule
  behind it is his from the day before: real defects should improve the rules without skills and prompts growing
  further, so a check comes first, and every new line of a rule or a skill needs a deletion somewhere else.
- Where: #25763, `automation/scripts/contract_check.py`
