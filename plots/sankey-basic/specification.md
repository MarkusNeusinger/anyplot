# sankey-basic: Basic Sankey Diagram

## Description

A Sankey diagram visualizes flow or transfer between nodes using links with widths proportional to flow values. It excels at showing how quantities distribute from sources to destinations, revealing patterns in resource allocation, process flows, and system transitions. The diagram makes it easy to identify major pathways and compare relative magnitudes of different flows.

## Applications

- Visualizing energy flows from sources (coal, gas, nuclear) through transformation to end uses (heating, transport, industry)
- Tracking budget allocations from revenue sources through departments to specific expense categories
- Analyzing website traffic paths from entry pages through navigation to conversion or exit points

## Data

- `source` (categorical) - the origin node of each flow
- `target` (categorical) - the destination node of each flow
- `value` (numeric) - the magnitude of flow between source and target
- Size: 5-50 flows (too many flows reduce readability)
- Example: invented amounts of one quantity in one unit that start at several named origins and end at several named destinations, directly or by way of a middle stage, with clearly larger and smaller flows among them; every middle node passes on as much as it receives, any loss as a destination of its own

## Notes

- Flows run one way: no flow leads back to a node it has already passed, neither directly (source equals target) nor by way of other nodes
- Where a flow skips a stage, its link runs above, below or between that stage's bars, not across or behind them, so it is not read as entering them
- Node labels should be clearly visible and not overlap with links
- Use distinct colors for different source categories or flow types
- Link opacity can help when flows cross over each other

## What a good version looks like

- A good version shows: every flow as a link from its source node to its target node, its width proportional to its value along its whole length, and each node as a bar as tall as its incoming or its outgoing links together, whichever is more, with no link from a node back to itself.
- A good version shows: nodes grouped in stages along the flow direction, in any vertical order; links that leave one bar for the same stage, or enter it from the same stage, do not cross each other; only the link widths and bar heights carry values.
- A good version shows: every node named by a label beside, above, below or on its bar, with neither the label nor a box behind it covering a link; amounts readable in the picture itself, as node totals or values on the links, with their unit, or what is counted, given in the labels, a title or a caption.
- A good version shows: distinct colors for the source categories or flow types, as the Notes ask, carried by the links so each can be followed from end to end; the link translucency the Notes allow, if used, keeps crossing links distinguishable in both themes.
- A good version shows: the basic variant's single flow diagram: besides the node bars, their labels, the links, the amounts and a legend if drawn, no highlighted links or nodes, reference lines, callouts or annotations of a dominant pathway, link colors from a second variable, or second diagram or panel.
- Expected, not a defect: links that cross unless they join one bar to one stage, blended color where translucent links overlap, hair-thin links, steep links that look narrower in the middle because width is measured parallel to the bars, and node bars of very different height or with links on one side only.
