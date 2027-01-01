# edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram

## Description

A hierarchical edge bundling diagram places the leaves of a hierarchy around a circle, grouped by their parent, and draws each link between two leaves as a smooth curve that follows the hierarchy from one leaf through its group, the center and the other group to the other leaf. Links that join the same pair of groups share most of that path and are pulled together into bundles. Where straight lines would only make a tangle, the bundles show at a glance which groups are strongly connected and which barely talk to each other.

## Applications

- Showing which modules of a software system call each other across packages
- Exploring citations between journals grouped by field
- Presenting connections between brain regions grouped by lobe

## Data

- `source` (categorical) - the leaf where the link starts, for example `json_parser`
- `source_group` (categorical) - the group of the source leaf, for example `core`
- `target` (categorical) - the leaf where the link ends, for example `log_writer`
- `target_group` (categorical) - the group of the target leaf, for example `utils`
- `weight` (numeric, optional) - the strength of the link, shown as line width
- Leaves: the distinct values of `source` and `target`; each leaf belongs to exactly one group
- Size: 30 to 80 leaves in 5 to 8 groups, with 80 to 300 links
- Example: an invented software system, with rows such as `json_parser,core,log_writer,utils,3` and `cart_view,display,json_parser,core,1`

## Notes

- Leaves of one group sit together on the circle, with a gap before the next group
- Leaf names stand outside the circle, rotated to follow the radius; each group is named at its arc or in a legend
- Each link is a smooth curve (for example a B-spline or chained Bézier) that starts and ends on its two leaves, with control points on the path leaf, group, center, group, leaf; a link inside one group is steered by that group alone and does not pass the center
- A bundling strength from 0 (straight lines) to 1 (full bundling) controls the curves; use about 0.85
- Links take the color of their source group, and a few words in the picture say which end that is (a legend title such as `Calling package` is enough); transparency keeps dense bundles readable
- Where a weight is given, a small key or a few words say what the line width means
- Prefer a relation with a direction, such as who calls, cites or supplies whom, because the color names the source; where the two ends are equal, a few words say which end gives the color
- In an invented example the widest links join leaves that plausibly belong together; a single thin link needs no reason of its own
- Where group arcs are drawn, they lie outside the leaves or level with them, so that every curve is seen to reach its leaf
- The hierarchy only guides the curves and is not drawn itself
- Differs from `chord-basic` and `circos-basic`, which draw flows between a few entities as ribbons with proportional width: here every link is its own thin curve, bundled along the hierarchy
- Reference: https://www.data-to-viz.com/graph/edge_bundling.html

## What a good version looks like

- A good version shows: the leaves around one circle, each group's leaves side by side with a visible gap before the next group, every leaf name outside the circle in line with its own leaf, and every group named at its arc or in a legend.
- A good version shows: each link as one smooth curve that starts and ends exactly on its two leaves and bends inward, so links between the same two groups visibly merge into a shared bundle.
- A good version shows: links colored by their source group, in the same group colors as the arcs or legend and with a few words on which end gives the color, translucent enough that bundles read as denser where more links run.
- A good version shows: where a weight is given, wider curves for stronger links and a key or a few words on what the width means; links within one group stay as short curves near that group's leaves.
- Expected, not a defect: bundles that overlap near the center, colors that blend where bundles cross, individual links that are hard to follow inside a dense bundle, an opposite pair of links (A to B and B to A) drawn along one shared curve, and the hierarchy itself not being drawn.
- A good version shows: where bundles overlap or cross, translucency and thin lines keep the separate bundles and their end groups distinguishable.
