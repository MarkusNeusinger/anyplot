### Fixed

- **The agent tests pass again after the new R sequence logo.** The R version
  of the sequence logo now draws its letters with a font package that the chat
  does not allow, so the chat declines that one file, as it does for a few map
  plots. The test that reads every R file in the catalogue expected that file
  to pass and failed every code pull request; it now lists the file with its
  reason. (#17225)
