# network-force-directed: Force-Directed Graph

## Description

A force-directed graph uses physics simulation to position nodes, where connected nodes attract each other and all nodes repel. This creates organic layouts that naturally reveal community structure, central nodes, and overall network topology without manual positioning. The algorithm balances attractive forces (edges pulling connected nodes together) and repulsive forces (nodes pushing apart) until reaching equilibrium.

## Applications

- Visualizing social network connections to identify communities and influential individuals
- Mapping software dependencies to understand module relationships and coupling
- Displaying knowledge graphs and ontologies showing concept relationships
- Analyzing co-occurrence networks in text analysis or biological interactions

## Data

- `source`, `target` (categorical) - the two nodes an edge connects; one row per edge
- `weight` (numeric, optional) - Edge weight affecting attraction strength
- `source_group`, `target_group` (categorical, optional) - the group of the edge's start and end node (e.g., a team or community), for coloring nodes by group
- Nodes: the distinct values of `source` and `target`; each node is labeled with its name
- Size: 20-200 nodes typical (larger networks may need filtering or aggregation)
- Example: Social network with 50 nodes representing people and edges representing friendships

## Notes

- Node size can optionally scale by degree (number of connections)
- Edge thickness can optionally represent connection strength or weight
- Use sufficient iterations to allow the layout to stabilize
- Consider node labels only for smaller networks or key nodes to avoid clutter

## What a good version looks like

- A good version shows: node positions from the force layout, not from data: no axes or grid, connected nodes close together and unconnected ones apart, and a fixed seed so the layout is reproducible.
- Expected, not a defect: some edge crossings, dense hub clusters and a few peripheral nodes.
- A good version shows: the irregular structure of a real network; a perfectly planar or symmetric picture suggests fabricated data.
- A good version shows: node size or color, when used, encoding one graph property (such as degree or community), with a legend or caption that says which.
- A good version shows: labels on hubs or key nodes, or on every node only when the network is small, readable instead of piling up inside clusters.
- A good version shows: edges thinner and lighter than the nodes, so the structure shows without an edge hairball hiding them; edge width varies only when it encodes weight.
