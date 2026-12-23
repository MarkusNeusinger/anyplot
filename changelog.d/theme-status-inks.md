### Fixed

- **The first word of a method-call link is readable.** In `plots.search()` at the top of every page, `mcp.connect()`,
  and `github.clone()`, the word before the dot was faded by opacity, down to 2.67:1 on the light page and 3.6:1 on the
  dark one. It now takes the muted ink that the style guide names for it, at 4.89:1 or more, from one shared style. The
  first word on the landing page's filled button is a little less faded (5.5:1 in dark mode instead of 4.0:1), and the
  plot of the day's `github.open()` and `// plot of the day` are no longer faded. (#23002)
- **Status text is readable in both themes.** A warning, an error, a success word, or a score was set in the palette's
  fixed amber, red, and green, which are made for dots, bars, and borders: amber text read 1.46:1 on the light page and
  red text 2.4 to 2.9:1 in dark mode. Words and icons now take three status inks with a shade per theme
  (`--ink-success`, `--ink-warning`, `--ink-error`), each at 4.5:1 or more on the page and on both panel backgrounds,
  which a test holds. You see it on the agent chat's data card and rounds, on the `reload` link after a chat error, on a
  spec's quality tab, in the filter menu, on the palette page's contrast table and controls (`compare ▸`, the picked
  comparison, the active sort), and on the admin pages. A lint rule refuses the fill colors as a text
  color. (#23002)
- **Green words at rest are readable on the light page.** The selected tab and the inline code of a spec page, the
  active filter and the React badge of the libraries page, the way home from a missing page, and the links and sorted
  columns of the admin pages were set in the brand green, 2.8 to 3.4:1 on the light page and its panels. They take
  the green ink now, at 4.6:1 or more there; lines, borders, and the hover keep the brand green. A tag that a similar
  spec highlights missed 4.5:1 in both themes (3.1:1 in dark mode), so its tint is lighter too. (#23002)
- **Stock controls are legible in dark mode.** The component library knew only the light theme, so every control that
  set no color of its own came out near black on the dark page: the copy button of a spec's code tab, the close button
  and the disabled send button of the feedback form, and the hover of the filter menu. It now has a dark palette of the
  site's own colors and follows the site's theme switch, so a new control is right by default.
  (#23002)
- **Rare tags on the statistics page are readable.** The tag cloud faded a tag by how seldom it occurs, down to 2.4:1 on
  the light page and 3.2:1 on the dark one. Its size, its weight, and the count beside it show that now, and the word
  keeps the soft ink (8:1 and more). The common weaknesses on the admin page follow the same rule. (#23002)
