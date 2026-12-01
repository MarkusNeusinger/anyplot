### Added

- **The pipeline can run on a second Claude subscription.** The repository
  variable `CLAUDE_AUTH` takes `subscription-2`, which uses the secret
  `CLAUDE_CODE_OAUTH_TOKEN_2` in all 13 Claude steps. Both tokens stay
  stored, so going back is the same one command, where overwriting the one
  secret would have lost the other account's token. A missing second token
  stops the job; it never falls back to the first account. The weekly
  report's cost reader knows the new mode.
