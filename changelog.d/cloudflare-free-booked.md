### Changed

- **The Cloudflare zone runs without the Pro features it did not need, and goes back to the Free plan on 2027-11-08.**
  The OWASP Core Ruleset (no event in 30 days), Precursor, and Speed Brain are off, and the two rules that only skipped
  Super Bot Fight Mode are deleted. `infra/cloudflare/README.md` records the zone as read on 2026-12-21, with the exact
  expressions of the rate limiting, cache, and configuration rules, which stood nowhere before. It also says what the
  Free plan takes away, what to check on the day of the move, and why Bot Fight Mode must stay off there.
- **The privacy page names the one cookie a visitor can get.** A normal visit sets none, and with Precursor off that
  holds again: on Monitor, it had set two for every visitor. Whoever Cloudflare asks to pass a bot check before a page
  opens gets `cf_clearance`, a strictly necessary security cookie that remembers the check was passed. The crawler copy
  says the same.

### Removed

- **The site smoke's secret token.** `scripts/site-smoke.mjs` and the audit's `site-shots.mjs` no longer send
  `X-Smoke-Token`, and `SMOKE_TOKEN` is gone from `.env.example` and the recipes: the Cloudflare rule that read it is
  deleted, and Super Bot Fight Mode lets a headless browser through. A page that Cloudflare challenges anyway still reads
  `SKIP` with exit code 2, and the line now points to the README section that says how to find the setting behind it.

### Fixed

- **Yandex and Baidu get the prerendered pages, the sitemap, and `llms-full.txt` instead of a Cloudflare challenge.**
  nginx fetches these from `api.anyplot.ai` through the edge, with the crawler's user agent but from a Google address,
  and two managed rules took that for a forged crawler. The three paths are exempt now. Measured on 2026-12-21: `403`
  before and `200` after; that it began with the move to Pro on 2026-11-09 is inferred. The daily
  `bot-serving-check.yml` had not noticed, because it asked as neither of the two. It now asks for a page as both and for
  the sitemap as Yandex, and a challenge on that hop fails the check with a line that says so.
