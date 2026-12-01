### Fixed

- **A second opinion no longer loses an answer that takes longer than four
  minutes.** While the model thinks, nothing moves on the connection, and a
  silent connection was dropped on the way after about 240 seconds without
  notice, so the request sat out its whole timeout, up to three times. That is
  why Gemini 4 Carbon gave no answer on most larger briefings. The script now
  sends TCP keepalive probes every 30 seconds. (#15557)
