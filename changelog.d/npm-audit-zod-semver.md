### Security

- **Two advisories in the frontend's lint tooling are closed.** `zod` 4.3.6 →
  4.6.7 (GHSA-mrhx-c7xc-m3w5, high: memory exhaustion while validating
  oversized collections) and both locked copies of `semver`, 6.3.1 → 6.3.2 and
  7.7.4 → 7.8.6 (GHSA-rfgr-cjwv-66j6, moderate: a slow regular expression in
  range parsing). They reach the repo only through the ESLint plugins and the
  TypeScript parser, so the site never carried them: the build is
  byte-identical before and after. (#23486)
