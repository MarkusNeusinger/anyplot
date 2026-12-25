### Fixed

- **Agent chat code validator: the code is parsed, no longer compiled.** The
  check runs inside the chat service, and it compiled the code to find the
  syntax errors that Python's parser accepts. Compiling can take far more time
  and memory than the size of the code suggests. The validator now finds the
  usual ones itself: a misplaced `return`, `break`, or `continue`, and a
  repeated keyword or parameter. The few that remain fail in the sandbox, like
  an error at run time. Dotted names of more than 100 parts and module paths of
  more than 200 characters are refused. No plot in the catalogue gains or loses
  "Use with my data". (#23860)
