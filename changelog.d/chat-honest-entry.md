### Changed

- **"Use with my data" shows only where the chat takes the picture.** The
  question behind the button used to be answered "eligible" for every picture
  nobody had opened in the chat yet, so on 147 plot pages the button led to a
  refusal. Now the chat's own check reads the file the catalogue holds at that
  moment, before anybody opens a session, and remembers the answer until the
  file changes: a regenerated picture gets its button without a deploy. The
  library menu inside the chat, a switch asked for in words and the admin's
  `.plot_all()` leave the refused libraries out too. `GET /agent/eligibility`
  without `library` answers for every library of a spec at once, and its answer
  says only `eligible`: the reasons stay in the admin lane. (#26400)

### Fixed

- **A column may be called "Frame", "Script", "Embed" or "Portal" in the five
  JavaScript libraries.** These words are also the names of page elements that
  the safety check refuses, and it refused them wherever they stood, so a table
  with such a column never became a plot in Chart.js, D3, ECharts, Highcharts or
  MUI X. The word alone is now plain text. While a file holds one, every place in
  it that makes an element or reads page markup has to show which elements,
  written out; a place that doesn't is refused. Three catalogue pictures that
  failed on the word alone now open in the chat. (#26400)
