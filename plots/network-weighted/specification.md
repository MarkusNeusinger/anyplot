# network-weighted: Weighted Network Graph with Edge Thickness

## Description

A weighted network graph displays relationships between entities using edge thickness to represent connection strength or weight. Unlike basic network graphs where edges are uniform, the varying line widths immediately communicate the relative importance of each relationship. This visualization makes it easy to identify strong vs weak connections, central hubs with many heavy links, and structural patterns in weighted relational data.

## Applications

- Analyzing trade flows between countries where thicker edges represent higher export/import volumes
- Visualizing communication patterns in organizations where edge weight shows message frequency between teams
- Mapping collaboration networks in research where thickness indicates number of co-authored papers
- Displaying transportation networks where edge weight represents passenger volume or freight capacity

## Data

- `source`, `target` (categorical) - the two nodes an edge connects, in either order, because the edges have no direction; one row per edge, and a pair that comes in several rows is drawn as one line with the sum of their weights
- `weight` (numeric) - connection strength/intensity mapped to edge thickness, a positive value
- `source_group`, `target_group` (categorical, optional) - the group of the edge's start and end node (e.g., a region), for coloring nodes by group
- Nodes: the distinct values of `source` and `target`; each node is labeled with its name
- Size: 10-50 nodes for clear visualization of weighted edges without clutter
- Example: an invented network of about 15 nodes and 25 to 30 edges, a few of them clearly heavier than the rest; where the weights are invented, countries, cities, institutions, companies and people get invented names too, because the numbers would read as facts about real ones

## Notes

- Edge thickness should grow continuously with the weight, not in a few classes, so that clearly different weights look different; avoid lines too thin to see or thick enough to bury nodes
- Explain the weight scale in a legend, in a caption or on the edges, with at least two weights and their unit, if they have one
- Nodes can optionally be sized by weighted degree (sum of connected edge weights)
- Use force-directed or spring layout to position nodes, allowing edge weights to influence attraction
- Draw one line per pair of nodes, with the sum of the weights where a pair comes in several rows or once in each direction; avoid edge overlap where possible to keep individual weights readable

## What a good version looks like

- A good version shows: edge thickness growing with weight, as the Notes ask, so a heavier connection is always the thicker line, with the thinnest edge still visible in both themes and the thickest not burying nodes or neighboring edges.
- A good version shows: node positions from the force-directed or spring layout the Notes ask for, not from data: no axes or grid, with strongly connected nodes tending to sit closer together.
- A good version shows: the weight scale explained with at least two weights as numbers, with their unit if they have one, by sample lines, by weights written on the edges or in a caption; a sample line is about as thick as the edges of its weight, and as dark or opaque too where that follows the weight.
- A good version shows: node size, when it varies, encoding weighted degree as the Notes allow, and node color, when it varies, encoding a group attribute, each named in a legend or caption.
- A good version shows: edges kept apart where possible, as the Notes ask, so each one's thickness can be read along its length, and no edge running clearly behind a node it does not join, where it would look like two other links. Nodes and their labels lie on top, and no label hides where an edge leads.
- Expected, not a defect: some edge crossings, thick edges converging on hubs, a few heavy edges dominating many thin ones and peripheral nodes held by a single light link.
