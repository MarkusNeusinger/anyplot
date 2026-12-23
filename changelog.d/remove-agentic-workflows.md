### Removed

- **The local `/regen` command.** It uploaded its renders to staging and then
  opened a pull request from the local checkout, which `impl-merge.yml`
  refuses since it acts only on pull requests the pipeline itself opened. Its
  helper `agentic/workflows/modules/regen/` and the tests go with it. To
  replace an implementation without the regen gate, dispatch
  `bulk-generate.yml` or `impl-generate.yml` with `regen_gate=false`, or adopt
  a file from a branch with `source_ref` (`docs/workflows/overview.md`). A
  `.regen-plan.md` or `.regen-history/` left in a checkout is no longer
  ignored by git; delete it (#22999).
- **The unused plan, build, test, review, and ship scripts.** The 17 files
  directly under `agentic/workflows/` and `agentic/workflows/modules/` were an
  early way to drive the repository through headless model CLIs; skills and
  subagents replaced them, and no workflow, skill, or command called them any
  more. Their tests go with them, as do the nine `cli_model_*` settings,
  `Settings.resolve_model`, and the `CLI_MODEL_*` block in `.env.example`,
  which nothing else read. A `CLI_MODEL_*` line left in a local `.env` is
  ignored. `agentic/README.md` now describes what the directory holds
  (#22999).
- **Seven slash commands that only those scripts used.** `/bug`, `/chore`,
  `/refactor`, `/classify`, `/implement`, `/review`, and `/document` were
  prompt templates of the scripts, and no other command, skill, or document
  sends you to them. Four more templates stay: `/pull_request`, which other
  commands and skills use, `/feature`, whose template the plan for the chat's
  15 libraries follows (`agentic/specs/261024-agent-all-libraries.md`), and
  `/commit` and `/test` (#22999).
