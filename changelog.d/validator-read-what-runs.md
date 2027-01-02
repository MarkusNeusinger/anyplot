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
  the chat accepted before is still accepted. (#26480)
- **Agent chat code validator: the page a pygal chart draws stays the chart's
  own.** A pygal plot no longer changes the elements of its page while the chart
  is drawn. A plot that shows more than its data, such as labels in the cells of
  a heatmap, adds them as SVG text to the finished picture, and the message says
  so. A value sets only the size, place, paint, and link of its mark, and the
  render sandbox checks the page that pygal writes for that as well. Every pygal
  plot of the catalogue that the chat accepted before is still accepted.
  (#26480)
- **Agent chat code validator: a JavaScript plot takes only the chart from its
  library.** Exports of a JavaScript chart library that hand out the page's
  window or load a file are refused, and a test checks every export of the
  installed libraries for new ones. A call of the page's own functions is refused
  by name, also where the code puts the name together from written pieces. Every
  JavaScript plot of the catalogue that the chat accepted before is still
  accepted. (#26480)
