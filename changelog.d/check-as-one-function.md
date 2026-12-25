### Changed

- **Agent chat: the check of the plot code is one function of its own.** The
  step that takes an adapter's edits to the code that renders (apply,
  validate, normalise, loader) moved from the pipeline into
  `agents/anyplot/code/check.py`. It takes plain data, returns plain data and
  loads neither ADK nor pandas, so it can move into its own process next. The
  pipeline and `run_data_code` reach it through `Services.checker`. The chat
  answers as before.
