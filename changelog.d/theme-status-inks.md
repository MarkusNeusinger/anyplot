### Fixed

- **Status text is readable in both themes.** A warning, an error, a success word, or a score was set in the palette's
  fixed amber, red, and green, which are made for dots, bars, and borders: amber text read 1.46:1 on the light page and
  red text 2.4 to 2.9:1 in dark mode. Words and icons now take three status inks with a shade per theme
  (`--ink-success`, `--ink-warning`, `--ink-error`), each at 4.5:1 or more on the page and on both panel backgrounds,
  which a test holds. You see it on the agent chat's data card and rounds, on a spec's quality tab, in the filter menu,
  in the contrast table of the palette page, and on the admin pages. A lint rule refuses the fill colors as a text
  color.
- **Stock controls are legible in dark mode.** The component library knew only the light theme, so every control that
  set no color of its own came out near black on the dark page: the copy button of a spec's code tab, the close button
  and the disabled send button of the feedback form, and the hover of the filter menu. It now has a dark palette of the
  site's own colors and follows the site's theme switch, so a new control is right by default.
