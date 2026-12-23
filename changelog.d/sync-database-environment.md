### Security

- **The sync's database login is stored for `main` only.** The job in
  `sync-postgres.yml` takes its four database secrets from the GitHub
  environment `production-database`, whose branch policy admits only `main`,
  instead of from the repository's secrets, which a workflow on any pushed
  branch can read. A manual start of the sync on another branch is refused.
  The job adds no deployment records (`deployment: false`), and a test fails if
  a job with a database secret stops naming the environment (#23093).
