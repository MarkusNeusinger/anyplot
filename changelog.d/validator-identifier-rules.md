### Fixed

- **Agent chat code validator: names are checked wherever the syntax keeps
  them.** The name rules read the identifiers that are nodes of their own, but
  Python also keeps identifiers as text on imports, `except` clauses, `match`
  patterns, and type parameters. The rules now read every identifier field,
  taken from the grammar itself, so a new Python version cannot add one unseen.
  Calls that a rule finds by name keep that name, and the JavaScript profile
  refuses names written with escapes. (#23694)
- **Agent chat code validator: a function is one the check can read.** pandas,
  seaborn, and statsmodels accept a function by its name in a string, and the
  rules read only strings written out in the call, against a list of what is
  forbidden. A function now has to be one of the file, a lambda, a builtin, one
  of a reviewed module, or a name from a list of reductions and transforms, and
  a list or dict of them is written in the call itself. Helpers that copy
  attributes or evaluate a formula from a string are refused, and so are what
  builds a class at run time and seaborn's `so.Agg` and `so.Est`, which keep
  their function until the plot is drawn. Both formulas of plotnine's
  `facet_grid` are read term by term, split as plotnine splits them. The refusal
  says how to write the function or the method names instead. The Julia profile refuses a computed
  member after a dot. Over the whole catalogue, one Python plot loses "Use with
  my data" until it is regenerated. (#23694)
- **Agent chat code validator: options and texts in a constant are read once.**
  The rules that follow a constant for `**` options, for a tooltip, or for an
  expression string read it again for every call that names it and for every
  constant that holds it. They now keep what they read, and code nested more
  than 100 levels deep is refused before the rules follow it. The forms in the
  tests, at the largest size a file may have, take about a tenth of a second
  each, where most took several seconds. An ordinary plot takes about as long as
  before. (#23694)
