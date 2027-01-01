### Added

- **The owner gets a mail when the site, the API, its database, or the chat goes down.** `infra/monitoring/setup.sh` sets
  up three Google Cloud uptime checks and four alerts, and can be run again to bring them up to date. The API has a new
  route for it, `GET /health/ready`, which answers 200 only while the database does: `/health` and the cached catalogue
  routes stay green without it. The crawler statistics leave these checks out. (#25820)
- **A failed deploy no longer goes unnoticed.** `deploy-watch.yml` waits for the Cloud Build deploys of the site, the
  API, the chat, and the chat's renderer after every push to `main` that starts one, looks once a day as well, and keeps
  one issue assigned to the owner: opened by a deploy that failed or never started, and closed by the first run that
  finds all four deployed. On 2026-12-22 a deploy of the site had failed, and the only trace was a cross beside the
  commit. (#25820)

### Fixed

- **The crawler and picture alarms now reach somebody.** The issues that `bot-serving-check.yml` and
  `render-match-check.yml` open had no assignee, and GitHub mails an issue only to the people it involves and to the
  repository's watchers, of whom there are none. Both are now assigned to the owner. Both workflows also keep to the
  issues they opened themselves, so a stranger's issue with the same title can no longer swallow an alarm. (#25820)
