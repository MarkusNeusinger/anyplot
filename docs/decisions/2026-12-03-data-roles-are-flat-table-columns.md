# A spec's data roles are columns of one flat table

- Date: 2026-12-03
- Proposed: some specs described a data role as a pair of nodes, a family of columns named in words, a list of objects with fields, or a value that no column holds, so the chat could bind only one column of such a role and the form check asked for constants that cannot exist. Four ways were on the table: rewrite those specs in the flat-table vocabulary that the role parser, the form check and the chat already read; add a typed field per role to `specification.yaml`; loosen only the form check; or keep the specs as listed exceptions.
- Decided: rewrite the specs, each role one column (an edge list of `source` and `target`, a family `name_1` through `name_n`, one row per object), after seeing the wording on two examples; regenerate all Python pairs of the changed specs in a block of their own right after the change, including the pairs that passed the check only by tagging one column; and hold those pairs out of the next regular block.
- Where: `docs/concepts/adaptable-code.md`
