# The chat always goes through the adapter

- Date: 2026-12-01
- Proposed: the design of 2026-10-09 let the chat skip its adapter model for a catalogue file that passes the
  adaptability check: put the visitor's table in place of the data block and render, without reading the rest.
  Nobody had built it. A second opinion found the gap while it asked what the new form of the files gives the
  chat, since that path was to be its payoff.
- Decided: no such path. Changing only the data block and not looking at the rest is not a good idea; the model
  looks at the file every time and changes next to nothing when it already fits. The adaptation is to be easy for
  the weak model the chat uses, and the code is to stay readable for people at the same time.
- Where: #15655
