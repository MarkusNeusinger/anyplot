### Security

- **Agent chat code validator: the text it reads is the text that runs.** The
  check reads the chat's code as text before the code runs or is exported, and
  in a few places the program that ran could differ from the one it had read.
  In plotnine plots, the expressions in aesthetics and facets now stay as they
  were written: a mapping goes straight into the plot, nothing can change it
  between the check and the drawing, and methods that evaluate what they are
  given are refused. Code is now always read as UTF-8, and R and JavaScript
  code has one meaning for where a line or a comment ends. The render sandbox
  enforces the plotnine rule and UTF-8 on its own as well. Every catalogue plot
  the chat accepted before is still accepted.
- **Agent chat code validator: one readable way for a pygal chart to draw its
  own shapes.** A pygal chart can draw more than its data, such as the cells of
  a heatmap with their labels. The check now reads everything a chart adds to
  the saved page: groups, shapes, and texts, with their geometry, colors, and
  font. Anything else is refused, and the message says what to write instead.
  Every pygal plot of the catalogue that the chat accepted before is still
  accepted.
