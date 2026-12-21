### Fixed

- **The form check's repair line asks for a list where the spec has several
  columns.** For a role such as `feature_1` through `feature_n`, the check
  refuses a single string and wants the list of column names, but its repair
  line asked for "one string constant per required column role". Regenerations
  followed it and failed the check again, for example with
  `FEATURE = "feature_"`. The line, in all four languages, and the convention
  in `prompts/adaptable-code.md` now name the list. No verdict changes
  (#22828).
