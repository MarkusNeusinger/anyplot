### Added

- **The repository reference says who can read the website's static files.** `docs/reference/repository.md` describes
  the folders of `gs://anyplot-static`: which ones are public because the website points browsers at them, which one
  needs an account with read access, and what a new folder needs. The font docs point to it, and the Google Cloud
  auditor checks the bucket against it. The test of the font loader now covers both faces, upright and italic.
  (#23290)
