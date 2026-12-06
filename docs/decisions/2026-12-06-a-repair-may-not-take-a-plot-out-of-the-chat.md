# A repair may not take a plot out of the chat; the rest of the chat's refusals wait

- Date: 2026-12-06
- Proposed: after the code-form rounds every Python file passed the form check, but the agent
  chat's validator still refused 199 of 2,596: 104 map files and 9 WebGL plots by design, and 86
  for constructs the chat bans. Two of those 86 had been served until a pipeline repair of the
  same rounds wrote a banned construct, because fresh generations and forced regenerations are
  approved by score alone. On the table: fix all 86 files, the pipeline gap, the remaining checker
  points and new findings before the release, or only part of it.
- Decided: close the pipeline gap first, then release. A file the chat served may not become one
  it refuses through a repair; such a review is not approved, the repair must remove exactly those
  refusals, and the live file stays when it cannot. The 86 refused files, the checker points and
  the new findings wait until every language has its code form.
- Where: #18810
