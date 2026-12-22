# Commands and docs for the coding agents

This directory holds what the coding agents that work on this repository read and write, apart from the
rules in [`CLAUDE.md`](../CLAUDE.md) and the skills in [`.claude/skills/`](../.claude/skills/).
[How anyplot is built with AI agents](../docs/concepts/ai-workflow.md) explains how the parts work together.

## Structure

```
agentic/
├── commands/       # Slash commands as prompt templates (audit.md, pull_request.md, release.md, ...)
├── docs/           # Project guide and model routing, written for agents
├── specs/          # Plans of larger changes
├── context/        # Notes on finished features
├── audits/         # Reports of the /audit command
├── workflows/      # modules/regen/: Python helper of the local /regen command
└── runs/           # Local output of skills and scripts (in .gitignore)
```

`.claude/commands/` is a symlink to `commands/`, so each file there is a slash command in Claude Code:
`commands/release.md` is `/release`. To hand work to another agent or model, follow
[`docs/agent-operations.md`](docs/agent-operations.md).
