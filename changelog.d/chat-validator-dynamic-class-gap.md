### Fixed

- **Agent chat code validator: close a runtime-built class gap.** The validator
  refused a dangerous attribute name only where it was written as a literal, so
  a class or namespace built at run time could carry one assembled on the fly
  and hand the numeric libraries a memory-access protocol. The runtime class
  and namespace builders are now refused across every library profile, and the
  `id` builtin with them, since no catalogue plot needs any of them (#22664).
