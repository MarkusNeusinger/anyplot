### Changed

- **Every data role of a spec is one column of a flat table.** 26 specs, among
  them the network graphs, the scatter matrix, the PCA biplot, the UpSet and
  Venn diagrams and the bullet chart, described some of their data as a pair of
  nodes, a family of columns named in words, a list of objects or a value no
  column holds, so the chat could bind only one column of it. Their data
  sections now name one column per role: a network is an edge list of source
  and target, a family is numbered columns, and a list of objects is one row
  per object. The spec template says the same, so new specs follow it.
  (#17534)
