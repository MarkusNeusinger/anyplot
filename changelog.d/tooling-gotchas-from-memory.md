### Added

- **Tooling lessons that lived only in one agent's memory are in the instruction files.** `CLAUDE.md` gains two rules,
  "Never use `git stash`" (the stash list is shared by every worktree; no `--delete-branch` from a worktree) and "A
  gate's own exit code decides" (`pipefail` for piped gates; pin the old value when a default flips), each with its
  incident in `.claude/guardrails.md`. The guardrails also say what else a delegate brief carries: scratch files
  prefixed with the agent's name, a "received" for scope changes, and waiting in the foreground. The `zweitmeinung`
  skill names the Flash settings for a large diff and the single `--attach`, the `babysit-pipeline` skill says not to
  enable a paused workflow for one dispatch, `docs/workflows/overview.md` states what expands in a `prompt:` block, and
  `docs/reference/performance.md` lists the Cloud Run metric pitfalls. A rule in the repository reaches every agent and
  every session; a memory reaches one. (#22799)
