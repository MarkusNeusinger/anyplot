### Changed

- **"Use with my data" shows only where the chat takes the picture.** The
  question behind the button used to be answered "eligible" for every picture
  nobody had opened in the chat yet, so on 147 plot pages the button led to a
  refusal. Now the chat's own check reads the file the catalogue holds at that
  moment, before anybody opens a session, and remembers the answer until the
  file changes: a regenerated picture gets its button without a deploy. The
  library menu inside the chat, a switch asked for in words and the admin's
  `.plot_all()` leave the refused libraries out too. `GET /agent/eligibility`
  without `library` answers for every library of a spec at once.

### Fixed

- **A column may be called "Frame", "Script", "Embed" or "Portal" in the five
  JavaScript libraries.** The safety check refused these words wherever they
  stood, so a table with such a column never became a plot in Chart.js, D3,
  ECharts, Highcharts or MUI X. It now refuses them where the code makes such an
  element: in a call that creates one, an option that names a tag, a JSX tag or
  markup, also when the word arrives through a variable, a joined string or an
  object's value. Three catalogue pictures that failed on the word alone now open
  in the chat.
