### Security

- **Agent chat code validator: the text it reads is the text that runs.** The
  check reads the chat's code as text before the code runs or is exported, and
  in two places the program that ran could differ from the one it had read. In
  plotnine plots, the expressions in aesthetics and facets now stay as they
  were written: a mapping goes straight into the plot, and nothing can change
  it between the check and the drawing. Code is now always read as UTF-8, and
  R code has one meaning for the end of a line. The render sandbox enforces
  the first two on its own as well. Every catalogue plot the chat accepted
  before is still accepted.
