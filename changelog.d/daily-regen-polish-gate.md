### Fixed

- **The spec-polish gate of `daily-regen.yml` goes by the files of the open
  PRs.** It asked GitHub's search for `in:files`, a qualifier that doesn't
  exist, so it matched text: an open PR that only named a spec held the polish
  back, and one that edited a spec without naming it did not. It now lists the
  open PRs with their files, counts a PR whose file list came back cut off as
  touching the spec, and skips the polish when the listing fails. Only spec
  mode is affected, because pair mode skips the polish anyway. (#15206)
