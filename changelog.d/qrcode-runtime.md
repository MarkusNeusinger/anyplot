### Changed

- **The Python plotting runtime includes `qrcode`.** Every per-library extra installs the QR encoder, and the generator's and the review's package lists name it. No extra installed it before, so `qrcode-basic` rendered only when a generation session found the package some other way: on 2026-12-02 the first session of three pairs stopped and asked for the package instead, and those generations failed. A QR code can't be drawn without an encoder, so the package belongs to the runtime. (#16349)
