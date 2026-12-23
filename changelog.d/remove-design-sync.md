### Removed

- **The design-sync scaffolding.** `.design-sync/`, `app/.designsync-fonts/`, `app/designsync-entry.tsx`, and
  `app/tsconfig.designsync.json` fed the sync of the design system to claude.ai/design, which was planned to end with
  standalone Claude Design on 2026-12-14. The app's build, its tests, and CI never read them. `.gitignore` now keeps
  MonoLisa font files out by name in every folder, not only in the removed one, and still ignores the folders that a
  sync left in a checkout. (#23289)
