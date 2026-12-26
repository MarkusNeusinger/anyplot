# dendrogram-radial: Radial Dendrogram

## Description

A radial dendrogram renders hierarchical clustering in a circular layout where the root node sits at the center and branches extend outward, with leaf nodes arranged around the circumference. This layout is a space-efficient alternative to linear dendrograms for large hierarchies, making it well-suited for datasets with hundreds of leaves. Branch lengths are proportional to distance or dissimilarity, preserving the quantitative interpretation of cluster merges.

## Applications

- Presenting clustering dendrograms for gene expression data with color-coded cluster assignments
- Grouping hundreds of samples, specimens or products by their measured traits in a compact circular form
- Showing customer or document clusters where many leaf labels need to be visible at once
- For a tree that already exists rather than one clustered from measurements, use tree-phylogenetic (a Newick tree) or network-hierarchical (a node and parent table)

## Data

- `labels` (string) - the name of the leaf, displayed around the circumference; one row per leaf
- `feature_1` through `feature_n` (numeric) - the measurements of each leaf, one column per feature; the distances between leaves are computed from them
- `clusters` (string or int, optional) - cluster assignment of the leaf, used to color branches or an outer metadata ring; when omitted, cut the tree into a few clusters
- Size: 20-500 leaf nodes recommended; radial layout excels where linear dendrograms become unwieldy

## Notes

- Root is positioned at the center; leaves are placed at equal angular spacing around the circumference
- Branch length (radial distance) should be proportional to merge distance/dissimilarity
- Color branches by cluster assignment using a categorical colormap
- A known group such as a species or family colors the branches only where each group forms its own branch, apart from a few strays; invented data is made that way. Otherwise the branches carry clusters cut from the tree, named Cluster 1, Cluster 2 and so on, and the outer ring can show the group
- Optional: add a color-coded ring around the outer edge to encode additional metadata (e.g., species family, department)
- Consider adding interactive tooltips for leaf labels when the number of leaves exceeds readable text size
- Compute the hierarchical-clustering linkage (merged pair, merge distance, cluster size per step) from the feature columns; the data holds the measurements, never a finished linkage
- A leaf with a missing measurement is left out before the linkage is computed, never filled with zero
- Features in different units are standardized (for example to z-scores) before the linkage, so no single unit dominates the distances

## What a good version looks like

- A good version shows: the root at the center and every leaf on the outer circumference at equal angular spacing, as the Notes ask; the angular order of leaves comes from the tree, arranged so that branches do not cross, and is not a measured quantity.
- A good version shows: every merge at a radial position set by its merge distance, as the Notes ask, so radial distances are the data and are never equalized by tree depth.
- A good version shows: the cluster assignment in categorical colors on the branches, as the Notes ask, or on the outer ring, as the Data allows, so each cluster reads as one colored sector of the circle.
- A good version shows: leaf labels, where drawn, outside their leaves around the circumference, oriented so that neighboring labels fan out around the circle instead of colliding, for instance rotated to follow their branches or set along the rim.
- A good version shows: the outer ring the Notes allow, if drawn, as a band of colored segments outside the leaves, each segment aligned with its leaf, with a legend for its colors.
- Expected, not a defect: merges at very uneven radii, junctions crowding toward the rim where similar leaves merge at small distances, long bare branches near the center, ring colors of a known group that alternate where the tree doesn't separate it, and, with hundreds of leaves, leaf labels that are tiny or left out.
