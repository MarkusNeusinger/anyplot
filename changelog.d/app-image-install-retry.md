### Fixed

- **One bad answer from the package registry no longer fails the site's deploy.** On 2026-12-22 `registry.yarnpkg.com`
  answered a single tarball with `502 Bad Gateway`, and the `deploy-app` build stopped there: Yarn 1 retries a lost
  connection, but not an error status on a tarball. `app/Dockerfile` now tries the install up to three times, 15 seconds
  apart, and a later attempt reuses what is already cached. An install that fails every time still fails the build
  (#22929).
