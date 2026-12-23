### Changed

- **Working on Todoist tasks no longer asks for permission each time.** `.claude/settings.json` allows reading, adding,
  changing, rescheduling, and completing tasks, and writing comments, under the name the connector has in a cloud
  session and under its local one. The comment tools write to tasks and to projects alike, and a rule can't tell the
  two apart. Deleting, and every other change to projects, sections, and labels, still asks. The workflows load the same
  file but can't reach Todoist: none of their credentials loads the connectors of a claude.ai account, which
  `docs/workflows/overview.md` now says (#23081).
