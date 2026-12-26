# network-directed: Directed Network Graph

## Description

A directed network graph visualizes relationships between entities using nodes connected by edges with arrows, indicating the direction of relationships or flow. Unlike undirected graphs, directed graphs reveal asymmetric relationships such as dependencies, hierarchies, or information flow. The arrows clearly communicate which entity points to which, making cause-and-effect relationships and directional dependencies immediately visible.

## Applications

- Mapping software module dependencies to understand build order and identify circular dependencies
- Visualizing citation networks where arrows show which papers cite which others
- Displaying organizational reporting structures or workflow approval chains
- Analyzing web page link structures to understand navigation patterns and page authority

## Data

- `source` (categorical) - the node an edge starts at; one row per edge
- `target` (categorical) - the node the edge points to; arrows run from source to target
- `weight` (numeric, optional) - edge weight that can affect edge and arrow thickness
- `source_group`, `target_group` (categorical, optional) - the group of the edge's start and end node (e.g., package layer), for coloring nodes by group
- Nodes: the distinct values of `source` and `target`; each node is labeled with its name
- Size: 10-50 nodes for clear static visualization (larger networks require interactive exploration)
- Example: Software package dependencies where arrows show import direction

## Notes

- Arrows should be clearly visible and appropriately sized relative to node size
- Consider curved edges when nodes have bidirectional connections to avoid arrow overlap
- Node position can use force-directed layout, hierarchical layout, or circular layout depending on data structure
- Arrow style (filled, open, curved) should be consistent throughout the graph
- An edge that would run beneath or across a node it doesn't join is led around it, or the node moves, so that no edge seems to start or end at the wrong node
- Where edge thickness, node size or node color encodes something, a key or a short line of text says what it stands for

## What a good version looks like

- A good version shows: every edge ending in an arrowhead that points from source to target, visible at the border of the target node instead of hidden beneath it and sized in proportion to the nodes, as the Notes ask.
- A good version shows: a consistent arrow style throughout the graph, as the Notes ask; where edges differ in thickness, the difference encodes the optional weight by one rule, as the Data allows, and the picture says what the thickness stands for.
- A good version shows: two nodes linked in both directions, if the data has such a pair, drawn so that both arrowheads can be told apart, for example as two curved edges, as the Notes suggest.
- A good version shows: node positions from a force-directed, hierarchical or circular layout, as the Notes allow, not from data, so without axes or grid; edges are thinner and lighter than the nodes they join, and no edge seems to start or end at a node that it only passes.
- A good version shows: every node labeled with its name, as the Data asks, each label readable and attached to its node, with edges and arrowheads kept out of the text; a legend alone does not name the nodes.
- Expected, not a defect: edge crossings, edges that run against the main direction where the data has cycles, arrowheads gathering around a node with many incoming edges, and nodes with only incoming or only outgoing edges.
