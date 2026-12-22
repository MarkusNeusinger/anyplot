### Fixed

- **Agent chat code validator: names are checked wherever the syntax keeps
  them.** The name rules read the identifiers that are nodes of their own, but
  Python also keeps identifiers as text on imports, `except` clauses, `match`
  patterns and type parameters. The rules now read every identifier field, taken
  from the grammar itself, so a new Python version cannot add one unseen. Calls
  that a rule finds by name keep that name, and the JavaScript profile refuses
  names written with escapes.
- **Agent chat code validator: a function is one the check can read.** pandas,
  seaborn and statsmodels accept a function by its name in a string, and the
  rules read only strings written out in the call, against a list of what is
  forbidden. A function now has to be a function, a lambda or a name from a list
  of reductions and transforms, helpers that copy attributes or evaluate a
  formula from a string are refused, and so is what builds a class at run time.
  The Julia profile refuses a computed member after a dot. Over the whole
  catalogue, one Python plot loses "Use with my data" until it is regenerated.
- **Agent chat code validator: the time of a check follows the length of the
  code.** A rule that follows a constant to its value now reads each constant
  once, at any depth, so nested constants add no more than their own length. An
  ordinary plot takes about as long as before.
