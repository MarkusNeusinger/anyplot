### Fixed

- **A review or a repair reads today's rules, whatever `main` the pull request
  was cut from.** The checkout of a pull request's head brought that older
  `main`'s prompts, settings, lock files and Python packages into the
  workspace. `workspace_overlay.py` replaces everything outside `plots/` by the
  version of the workflow's own ref, right after the checkout, and hides it
  from git, so a commit on the branch still holds the pair's files only. It
  replaces the step that overlaid `prompts/` on feature branches. (#15220)
- **A repair refuses a head that changes more than its pair's two files.**
  `impl-repair.yml` runs `pr_tree_check.py` before the checkout, as
  `impl-review.yml` does, and a refused head gets no label, comment or retry.
  Both fetch `main` first, so a head updated from a newer `main` passes.
  (#15220)
- **`impl-merge.yml` checks out `main` on the label event.** There the
  workflow's own commit is the pull request's merge commit. (#15220)
