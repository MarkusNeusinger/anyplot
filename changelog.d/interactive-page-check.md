### Added

- **A new plot's interactive page is tried out in a browser before its pull
  request opens.** The review sees only the picture, so a page whose hover
  names no value or shows `undefined` passed like a good one. Of 3,604 live
  pages, about 1,280 answered no hover and 265 showed a broken text or an
  error. `automation/scripts/page_check.mjs` now opens the page, hovers up to
  90 marks and places, clicks the legend and names what fails; the generation
  and repair sessions fix it before they commit. The prompts ask every
  interactive library for a hover that names its values. (#24780)
