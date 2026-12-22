# fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)

## Description

A fishbone (Ishikawa) diagram lays out all suspected causes of one problem along a horizontal spine that ends in the problem statement at the head, usually on the right. Each cause category is a slanted bone joining the spine, and the single causes are short labeled ribs on that bone, with optional finer sub-causes attached to their ribs. It shows at a glance every candidate cause of one effect, sorted by where it comes from, which makes it the standard tool for structured root cause analysis.

## Applications

- Root cause analysis of a production defect in a quality circle, sorting causes into categories such as Machine, Method, Material, Man, Measurement and Environment
- Reviewing an incident in a hospital or in IT operations, collecting contributing factors by source before deciding on corrective actions
- Teaching structured problem solving in Six Sigma and engineering courses

## Data

- `category` (string) - the bone a cause belongs to, for example Machine
- `cause` (string) - one rib on that bone, for example worn bearing
- `sub_cause` (string, optional) - a finer cause attached to the rib, for example missed lubrication; empty when the cause has no sub-cause
- Size: 4 to 8 categories with 2 to 4 causes each
- Example: the problem "High scrap rate on line 3" with the six categories Machine, Method, Material, Man, Measurement and Environment, three causes each, and a sub-cause on a few of the causes; or another invented problem with its own categories, such as late parcel deliveries, long waiting times in a clinic or uneven bread from a bakery
- The problem at the head is one constant text, not a column

## Notes

- Every cause is attached to the bone of its category, and every sub-cause to its cause
- A sub-cause answers why its cause happens; it does not repeat the cause in other words or name its consequence
- A cause label stands either at the end of a short rib or on top of a rib that is at least as long as the label
- Bones alternate above and below the spine at even spacing, singly or in opposite pairs, and lean away from the head
- Bones and their ribs may be colored by category, one color each; the color only repeats the category name and needs no legend
- The problem statement sits at the head of the spine, set off by a box or a head shape
- Each category name is labeled at the outer end of its bone
- All text is horizontal and free of overlaps
- No axes, ticks or gridlines, because positions carry no scale
- No existing spec shows causes on a spine: the tree and mind map forms branch from a root, while here the categories meet one line that leads to the effect

## What a good version looks like

- A good version shows: one horizontal spine that runs up to the boxed or head-shaped problem statement without a gap, with every category bone joining that spine and no axes, ticks or gridlines.
- A good version shows: bones alternating above and below the spine at even spacing, each leaning away from the head, with its category name at the outer end.
- A good version shows: every cause as a short rib on the bone of its own category and every sub-cause attached to its cause and visibly one level below it, for example in smaller or softer text on its own twig, with all labels horizontal and readable.
- A good version shows: the basic variant's spine, problem statement, named category bones, cause ribs and sub-causes only, with color, if used, only repeating the category, and no scores, rankings, reference lines, highlighted root causes or callouts.
- Expected, not a defect: a text-heavy diagram, bones of unequal length, categories with different numbers of causes, and empty space between bones.
- A good version shows: where a bone carries more causes or sub-causes than its neighbours, the bone is longer or the ribs are spread so no label touches another label or a bone.
