### Changed

- **The R runtime installs qrcode.** `.github/actions/setup-r` installs the
  `qrcode` package from the same Posit snapshot (0.3.0, which adds only
  `assertthat`), and the agent renderer's R package list follows, as a test
  requires. The R catalogue's QR code plot loads it, so every regeneration of
  qrcode-basic in ggplot2 failed without renders. The generator's and the
  review's R package list name it, with `qrcode::qr_code()` as the example,
  as the Python runtime did when it gained qrcode. The agent chat's R
  validator still refuses the package, so the chat's readiness for that plot
  stays as it is (#19240).
