# mindmap-basic: Mind Map with Colored Branches

## Description

A mind map puts one central topic in the middle and lets its main branches grow out to the left and to the right, each splitting into finer ideas. Every main branch has its own color for its whole subtree, and its lines are curved and get thinner toward the outside, so depth reads from line width as well as from distance to the center. It shows at a glance which themes belong to a topic and how each of them breaks down into keywords.

## Applications

- Collecting and sorting ideas in a team before planning a project, such as the themes and tasks of a product launch
- Summarizing a textbook chapter or preparing the outline of an essay at school or university
- Giving an audience the outline of a talk on a single slide, with one branch per section

## Data

- `node` (string) - unique ID of the idea, for example `rain_barrel`; one row per idea
- `parent` (string) - ID of the idea it belongs to, empty for the central topic; each row is one parent-child connection
- `label` (string) - the text shown, one keyword or a short phrase, for example `Rain barrel`
- `sibling_order` (integer, optional) - position among the ideas with the same parent, for example `2`
- Size: 20 to 40 nodes with 4 to 8 main branches and 2 or 3 levels around the center
- Example: planning a garden, with rows such as `garden,,Plan a garden,`; `water,garden,Water,2`; `rain_barrel,water,Rain barrel,1`, and main branches such as Water, Soil, Plants, Tools, Budget and Schedule

## Notes

- Each idea truly belongs under its parent, for example as a part, aspect, step, example or detail, and fits the ideas beside it. In a map about restoring a wetland, "Clear ditches" is wrong beside "Raise water table", because cleared ditches drain the land
- The number of main branches is split as evenly as possible between the left and the right side of the central topic; ideas keep their `sibling_order` within their parent where it is given. The main branches may run clockwise around the center, run from top to bottom on each side, or alternate between the sides
- Each main branch keeps one color for its whole subtree, the colors are clearly distinct from each other, and the central topic stands out from all of them, for example as a larger node in the neutral text color
- Lines are smooth curves, connected without gaps from the center outward, with the main branches reaching the central topic (a thin outline in the page color around it is no gap), and thinner at each level
- Labels are horizontal, free of overlaps, and stand just above, beside or at the end of their own line, clear enough that no line cuts through the text; a descender that reaches the line is fine. The text on the left side grows toward the left and the text on the right side toward the right
- No axes, ticks or gridlines, because positions carry no scale
- Differs from `network-hierarchical`, which puts the root at the top or left with nodes on fixed levels, and from `dendrogram-radial`, which clusters measured data; here branches grow from the center to both sides, and color and line width show branch and depth
- Reference: https://en.wikibooks.org/wiki/Note_Taking/Mind_Mapping

## What a good version looks like

- A good version shows: one central topic that stands out from every branch, with the main branches split as evenly as possible between its left and its right side.
- A good version shows: each main branch and its whole subtree in one color of its own, so every idea can be traced to its theme by color alone.
- A good version shows: smooth curved lines that join without gaps from the center outward and get visibly thinner at each deeper level.
- A good version shows: horizontal labels just above, beside or at the end of their own line, reading away from the center on each side, with no label crossing another label or the line of another idea, and no line cutting through a label.
- A good version shows: the basic variant's encodings only, namely the tree from node and parent, the label text, branch color and depth by line width, on a plain background without axes, ticks, gridlines, legend, reference lines, highlights or callouts.
- Expected, not a defect: branches of unequal size and depth, a lopsided outline where one side holds a larger branch, a straight line to an idea at the same height as its parent, and empty space between short branches.
