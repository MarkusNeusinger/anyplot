### Changed

- **A confirmed code-only change request carries in the regen gate.** A
  regeneration whose change request asked for a change only the code shows,
  such as zone boundaries read from table columns instead of a constant, now
  replaces the live file when the review confirms the request applied and
  lists no visible improvement, and the two renders stay within the identity
  bound, as long as the review finds no regression, the data scenario and the
  encodings stay unchanged, and the score tolerance and the full criterion
  floor hold. Such merges carry the reason code `change_request_identity`.
  Until now the gate kept them for no visible improvement; a visible
  improvement still needs a carrier, so a request for a visible change does
  not merge on the request alone. (#18585)
