### Changed

- **The chat accepts R plots that measure their labels and D3 plots that set text
  along a path.** The validator of the chat admits systemfonts' `string_width`,
  as long as the call names no font file, and an `href` attribute that refers to
  a part of the same picture. Four more catalogue plots become eligible:
  curve-hype-maturity, mindmap-basic, and sequence-diagram-uml in ggplot2, and
  edge-bundling-hierarchical in D3. (#27096)
- **The chat draws plotly's large scatter plots as SVG.** The browser of the
  renderer has no WebGL, so a catalogue file that draws its points with
  `Scattergl` was refused. The form the chat works on now has `Scatter` in its
  place, which draws the same picture. This opens bifurcation-basic, whose
  200,000 points take about five seconds, and manhattan-gwas. (#27096)

### Fixed

- **A title keeps its catalogue size in the chat.** The chat starts from a
  catalogue file with an empty title, and many files choose the title's font size
  by its length. An unchanged form stopped with a division by zero or drew an
  empty picture, and a short new title could come out larger than the
  catalogue's. The length now counts as at least that of the catalogue text, in
  all four languages; this changes the form of 1,002 files. (#27096)
- **A table's column may be called `location` or `action` in the chat's
  JavaScript plots.** The code check refused a row object whose key comes from
  such a column's name, also for `href`, `src`, `ping`, `onset`, or `once`,
  although the same key written out passed. It now judges both alike. (#27096)

### Security

- **Agent chat code validator: a name built step by step is read in full.** Where
  JavaScript code puts a text together in several steps, the check compares what
  each step adds, and no longer only the text that stands in one place. Every
  catalogue plot the chat accepted before is still accepted. (#27096)
- **Agent chat code validator: one answer for every spelling of a name.** R and
  JavaScript have several ways to write the same name or the same call. The
  check now reads these forms alike, and refuses the few that hide what they
  name. No catalogue plot uses one of those. (#27096)
