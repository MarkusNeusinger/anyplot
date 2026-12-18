# Identical renders outweigh the review's change flags on the adapt route

- Date: 2026-12-17
- Proposed: on the adapt route, the review's `encodings_added` and `scenario_changed` blocked a conversion even when the render comparison showed the two sources' pictures within the identity bound of 0.50 % changed pixels; a recorded case was a pair at 0.25 %.
- Decided: when the render comparison puts the pair within the bound, the render record wins, and the two flags don't block the adapt merge, on a `-basic` spec too; above the bound nothing changes. He picked the recommended option on the end-list decision page and gave no reason of his own; the proposal's reason was that for an identical picture the render record is the ground truth. A regression the review lists still blocks the route.
- Where: #22651
