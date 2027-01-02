# A title in the chat keeps the size it has with its catalogue text

- Date: 2027-01-02
- Proposed: the chat empties the catalogue title before it adapts a plot, and a file that chooses the title's size by its
  length then measured a title of length 0. The size became a division by zero or far too large, and a short new title
  came out larger than the catalogue's.
- Decided: a title keeps the size it would have with its catalogue text, and never gets a larger one than the catalogue
  file draws. This replaces the handling of 2026-10-29, which knew that the emptied title was measured and left it so. He
  gave no reason of his own.
- Where: #27096, `agents/anyplot/code/title_length.py`
