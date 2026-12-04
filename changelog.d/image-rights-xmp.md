### Added

- **Rights metadata embedded in every published render.** `core/images.py` now
  writes an XMP packet (creator, credit line, copyright notice, web statement
  and licensor URL pointing at `/legal`) into each PNG after pngquant and into
  each WebP, so Google Images can show "Image metadata" and the statement
  travels with downloads and hotlinks. The values live once in
  `core/constants.py` and feed the bot pages' JSON-LD `ImageObject` too, so file
  and page never disagree. Existing renders pick it up as they are regenerated.
  (#17904)
