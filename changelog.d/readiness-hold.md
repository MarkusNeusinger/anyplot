### Changed

- **A repair can no longer take a plot out of the chat.** Before a plot's code
  goes live, an AI review scores it and a repair round fixes what the review
  found. On the way to a new plot or a forced regeneration only the score
  decided, so a repair could write code the chat of "Use with my data" refuses
  into a file the chat used to adapt: on 2026-12-05 two of 114 adopted plots
  lost the chat this way, one because a review line had asked for a package the
  chat bans. Now such a file is not approved whatever its score: the review
  names the refusals, the repair must remove exactly those without changing the
  picture, and if it cannot, the live file stays. Review lines no longer make
  the generator or the repair write a construct the chat refuses. (#18810)
