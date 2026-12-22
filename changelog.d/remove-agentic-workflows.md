### Removed

- **The unused plan, build, test, review, and ship scripts.** The 17 files
  directly under `agentic/workflows/` and `agentic/workflows/modules/` were an
  early way to drive the repository through headless model CLIs; skills and
  subagents replaced them, and no workflow, skill, or command called them any
  more. Their tests go with them, as do the nine `cli_model_*` settings,
  `Settings.resolve_model`, and the `CLI_MODEL_*` block in `.env.example`,
  which nothing else read. A `CLI_MODEL_*` line left in a local `.env` is
  ignored. `agentic/README.md` now describes what the directory holds.
