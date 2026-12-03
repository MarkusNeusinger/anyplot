### Changed

- **The chat accepts the R sequence logo.** The R version of the sequence logo
  draws each letter as a shape, from the letter's outline in a font file, and
  the chat refused it because the font package it uses was not on the chat's
  list of allowed packages. The chat now allows exactly the three functions
  that find a font and read a letter's outline, and still refuses everything
  else in that package, such as downloading or installing fonts. (#17283)
