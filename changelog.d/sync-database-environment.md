### Security

- **Only `main` can use the sync's database login.** The job in
  `sync-postgres.yml` takes its four database secrets from the GitHub
  environment `production-database`, whose branch policy admits only `main`,
  instead of from the repository's secrets, which a workflow on any pushed
  branch can read. A manual start of the sync on another branch is refused.
  The job adds no deployment records (`deployment: false`), and a test fails if
  a job with a database secret stops naming the environment.
