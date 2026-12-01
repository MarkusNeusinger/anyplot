### Changed

- **The adaptable-code design drops the path that skips the chat's adapter.**
  It was planned for files that pass the adaptability check and never built.
  The document now says what the owner decided: the model reads the file
  every time and changes next to nothing when it already fits. (#15655)
