### Security

- **No server log line carries what a visitor sent in the chat.** An audit of
  every log line of the API, the agents service and the renderer, in the code
  and in the 30 days of production logs that are kept, found no chat content in
  the logs, but paths on which a failure could have written some, mostly through
  the text of an exception that a library or the web server prints on its own.
  On Cloud Run, the traceback of a failed request now names classes, codes and
  code lines and never an exception's message, and the agents service and the
  renderer withhold the messages of library loggers (`core/service_logs.py`).
  The tool lines of the agents service carry only known tool names and a salted
  hash of the arguments, and the API no longer logs the URLs it calls, which
  hold the chat's session id. (#26140)

### Fixed

- **A request the API cannot echo is answered 422, not 500.** The validation
  handler returns the rejected input with its error, and an input that JSON
  cannot carry made the handler itself fail. Such an input is now left out of
  the answer. (#26140)
- **A chart label cut inside an emoji no longer fails the chat's render.** The
  renderer could not encode half an emoji in the list of drawn texts and
  answered with an error; it now puts a question mark there. (#26140)
