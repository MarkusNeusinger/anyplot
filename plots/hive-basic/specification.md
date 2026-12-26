# hive-basic: Basic Hive Plot

## Description

A hive plot arranges network nodes on radial axes based on node properties (such as degree, category, or other attributes), enabling reproducible and directly comparable network visualizations. Unlike force-directed layouts which can produce different arrangements for identical networks, hive plots always render the same network identically, solving the "hairball" problem of traditional network graphs and making structural comparisons reliable.

## Applications

- Comparing software dependency networks across versions to identify structural changes
- Analyzing social network patterns where reproducibility is required for publication or reporting
- Visualizing biological interaction networks (protein-protein, gene regulatory) for systematic analysis

## Data

- `source`, `target` (categorical) - the two nodes an edge connects; one row per edge
- `source_group`, `target_group` (categorical) - the group of the edge's start and end node, which assigns each node to its axis (typically 2-3 groups, e.g., module type)
- `weight` (numeric, optional) - edge weight that can affect edge width
- Nodes: the distinct values of `source` and `target`; a node's position along its axis comes from a property computed from the edges, such as its degree
- In synthetic data every edge joins nodes of two different groups and each pair appears once, so a node's degree equals the number of curves drawn at it
- Size: 20-100 nodes for clear visualization; axes should have balanced node counts
- Example: A software module dependency network with nodes assigned to axes by module type (core, utility, interface)

## Notes

- Use 2-3 radial axes for clarity; more axes reduce readability
- Node position along each axis should encode a meaningful property (e.g., degree, centrality, or alphabetical order), by its value or by rank, highest outermost unless a caption says otherwise
- Every node can be seen: with position by rank, nodes of equal value take neighboring ranks in a fixed order, such as by name; with position by value, they sit side by side across the axis, and close values may overlap a little
- If a table holds edges within one group, leave them out, because they have no place between two axes, and give their number in a short note
- Edge bundling or transparency helps with dense connections between axes

## What a good version looks like

- A good version shows: the 2-3 radial axes the Notes ask for, straight lines spreading from a common center, each labeled with the node group it carries.
- A good version shows: every node on the axis of its group, or right beside it where values are equal, at a distance from the center set by one node property such as degree; a caption, legend or axis note names the property and says where nodes are only put in order by it, such as "rank by degree".
- A good version shows: edges as smooth curves between nodes on different axes, thinner and lighter than the nodes, and translucent or bundled where they are dense, as the Notes suggest, so bands of connections stay traceable.
- A good version shows: the basic variant's axes, nodes and curved edges, with the edge width by weight the Data allows, and no reference lines or rings, highlighted nodes or edges, callouts, duplicated axes for links within a group or second panel.
- Expected, not a defect: edges crossing and bunching near the center, nodes crowding one stretch of an axis where many share similar values, bare stretches of axis and empty canvas corners around the radial shape.
