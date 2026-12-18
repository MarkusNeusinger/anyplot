### Changed

- **The last six matrix specs name one column per data role.** The two
  dendrograms, the clustered and correlation heatmaps, the learning curve and
  the partial dependence plot described part of their data as a matrix, so the
  form checks for R, Julia and JavaScript could not pass and the chat could not
  bind a visitor's table to them. Their data sections now describe one flat
  table: standardized measurements per item for the dendrograms (the linkage is
  computed), observations per variable for the correlation heatmap, long row,
  column and value cells with an optional row group for the clustered heatmap,
  one row per training set size and fold for the learning curve, and one row
  per grid value with an optional confidence band for the partial dependence
  plot, whose individual curves and rug now belong to ice-basic or nowhere. The
  radial dendrogram is for trees clustered from measurements, and points to
  the tree specs for a tree that already exists. No catalogue spec has the
  matrix shape any more. (#22665)
- **Four spec bullets that read two ways now read one way.** The pictogram
  draws every row in one color, the wind rose stacks by a new optional
  `group` column, the innovation radar spans a partial arc between 180 and 270
  degrees that leaves room for the legend, and the gauge's values increase
  clockwise from the left. The Campbell diagram's critical speeds are marked
  as computed from the other columns, and the family bullets of the Campbell
  diagram and the styled line plot say that each column's name labels its
  curve. (#22665)

### Fixed

- **The chat binds a visitor's table to the retyped specs as they mean it.**
  The correlation heatmap and both dendrograms take every measurement column,
  not the first 12, since each one enters the computation. A column named
  `cluster` colors the radial dendrogram instead of joining its features. The
  partial dependence band binds only to columns named as bounds, so two extra
  curves are no longer drawn as a band. A pasted clustered matrix with a group
  column beside its row labels gets the long-form offer and keeps the group,
  and a row group no longer hides a repeated cell. (#22665)
