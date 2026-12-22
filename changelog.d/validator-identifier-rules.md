### Fixed

- **Agent chat code validator: names are checked wherever the syntax keeps
  them.** The name rules read the identifiers that are nodes of their own, but
  Python also keeps identifiers as text on imports, `except` clauses, `match`
  patterns and type parameters. The rules now read every identifier field, taken
  from the grammar itself, so a new Python version cannot add one unseen. Calls
  that a rule finds by name keep that name, and the JavaScript profile refuses
  names written with escapes.
