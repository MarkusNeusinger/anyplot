### Changed

- **The `optimize-spec` skill leaves good pictures alone and checks facts with a program** — the full treatment is for
  the most used plot types; in the rest only wrong, misleading, or hard-to-read pictures are drawn again. Drafts of
  change requests now recompute what a picture states as fact (positions, counts, readable codes), let a real station,
  data set, or species name stand only over published numbers, and leave out trifles on a `-basic` spec, where one
  missed item keeps the old picture. The `babysit-pipeline` skill has a recipe for a merge run that stands still
  before it merged anything. (#24049)
