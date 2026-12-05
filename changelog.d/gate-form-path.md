### Changed

- **Better code counts as an improvement in the regen gate.** A regeneration
  that converts a pair to the adaptable-code convention, the predecessor
  failing the form check and the new source passing it, now replaces the live
  file even when its renders differ and the review saw no visible improvement,
  as long as the review finds no regression, the data scenario and the
  encodings stay unchanged, and the score tolerance and the criterion floor
  hold. Such merges carry the reason code `adapt_form`. Until now only
  pixel-identical conversions merged without a carrier, so a same-looking
  picture with better code was kept; users pick a plot by its picture and
  then use its code. (#18265)
