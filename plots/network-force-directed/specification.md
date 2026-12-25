# network-force-directed: Force-Directed Graph

## Description

A force-directed graph lets simple forces place the nodes of a network: linked nodes pull each other together and all nodes push each other apart until the layout settles. Densely linked groups gather and loosely linked ones drift apart, so communities, the links between them and well-connected nodes show up without placing anything by hand. Of the positions, only nearness can be read, and only roughly: up, down, left and right mean nothing, a place in the middle does not prove importance, and another start can give a different picture of the same network.

## Applications

- Visualizing social network connections to identify communities and influential individuals
- Mapping software dependencies to understand module relationships and coupling
- Displaying knowledge graphs and ontologies showing concept relationships
- Analyzing co-occurrence networks in text analysis or biological interactions

## Data

- `source`, `target` (categorical) - the two nodes an edge connects, in either order; one row per edge, and several rows for the same pair make one line and one link, with their weights added up
- `weight` (numeric, optional) - strength of the link, larger meaning more closely tied; it may pull the two nodes closer and set the edge width
- `source_group`, `target_group` (categorical, optional) - the group of the edge's start and end node (e.g., a team or community), for coloring nodes by group
- Nodes: the distinct values of `source` and `target`, which are also the names to print
- Size: 20-200 nodes typical (larger networks may need filtering or aggregation)
- Example: an invented network of about 25 to 60 nodes, usually in a few groups, with one to three times as many edges as nodes and a few nodes that have clearly more links than the rest; where the links are invented, the nodes get invented names too, because a made-up link between real people, companies or genes would read as a fact

## Notes

- Node size can scale with the number of links; a few words in the picture then say so
- A weight, where given, is the strength of the link: larger means more closely tied, which can pull the two nodes closer and widen the line; with a distance or cost, smaller means more closely tied. Several rows for the same pair make one line, and their strengths add up
- Let the layout run until it settles, and make it the same on every run
- Print at least the names of the hubs or other key nodes; a small network can carry every name. Where the plot is interactive, hovering over a node shows its name
- Differs from `network-basic`, a small network whose single links can be followed, from `network-weighted`, where line width is the message, and from `network-directed`, where the arrows are: here the layout is the message, with its groups, the bridges between them and the hubs
- Where most nodes are linked to many others, the picture becomes a tangle whatever the layout: `heatmap-adjacency` usually shows such a network better

## What a good version looks like

- A good version shows: node positions from the force layout, the same on every run and without axes or grid lines: densely linked nodes gather, and groups with few links between them stand apart. Nodes cover each other seldom and only slightly, none lies under a legend, and none is pressed into a row along the border.
- A good version shows: where the data is invented, a network with a structure to find: a few nodes with clearly more links than the rest, or closely linked groups joined by fewer links. A named subject that is built otherwise, such as a chain, a mesh or one tight group, may look that way.
- A good version shows: what the nodes and the lines stand for, in a few words in a title, caption or legend, unless the names make it plain. Node size, color, shape, rings, line width, dashes and arrowheads, where used, each have one meaning that is named there too; node size is usually the number of links.
- A good version shows: names at the hubs or other key nodes at least. Each is the name from the data, not a stand-in such as "hub", clearly belongs to one node, right beside it or joined to it by a short line, covers none of the other nodes or names and can be read where lines pass.
- A good version shows: one line for each linked pair and none between nodes that are not linked. Lines are thinner and quieter than the nodes but visible in both themes, so no tangle hides the structure. Outside dense clusters, none passes behind the middle of a node it does not join, where it would look like two links.
- Expected, not a defect: some crossing lines or hardly any, dense clusters whose nodes can still be told apart, a few nodes far out on one or two links, separate parts where the network is not connected, and mixed colors where a color stands for a kind of node and not for a closely linked group.
