### Security

- **Four indirect packages move to versions without known advisories.** Only the
  lock files change: `filelock` 4.7.0 and `docutils` 0.23.2 in `uv.lock`,
  `cross-spawn` 7.1.2 and `minimatch` 11.0.31 in `app/yarn.lock`. The two web
  packages are build and test tools and never reach the browser. The advisory
  for `pillow` stays open, because no fixed release exists yet; it concerns
  `ImageMath`, which this repository doesn't use (#24735).
