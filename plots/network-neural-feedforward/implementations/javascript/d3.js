// anyplot.ai
// network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 210, right: 70, bottom: 110, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const MAX_DRAWN = 10; // a wider layer draws half of these above a vertical ellipsis and half below

// Columns: set these to your data's column names
const LAYER_ORDER = "Layer order"; // role: layer_order
const LAYER_NAME = "Layer name"; // role: layer_name
const LAYER_TYPE = "Layer type"; // role: layer_type
const UNITS = "Units"; // role: units
const ACTIVATION = "Activation"; // role: activation

// Data: replace this block with your own records, one object per row
const data = [
  { [LAYER_ORDER]: 1, [LAYER_NAME]: "Traveller profile", [LAYER_TYPE]: "input", [UNITS]: 36, [ACTIVATION]: null },
  { [LAYER_ORDER]: 2, [LAYER_NAME]: "Hidden 1", [LAYER_TYPE]: "hidden", [UNITS]: 64, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 3, [LAYER_NAME]: "Hidden 2", [LAYER_TYPE]: "hidden", [UNITS]: 32, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 4, [LAYER_NAME]: "Hidden 3", [LAYER_TYPE]: "hidden", [UNITS]: 16, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 5, [LAYER_NAME]: "Holiday type", [LAYER_TYPE]: "output", [UNITS]: 8, [ACTIVATION]: "softmax" },
];

// Plot: reads only data and the constants above
const layers = data
  .filter((d) => d[LAYER_ORDER] != null && d[UNITS] != null && d[UNITS] > 0)
  .sort((a, b) => d3.ascending(a[LAYER_ORDER], b[LAYER_ORDER]));

// Drawn circles per layer: all units, or a top and bottom group around an ellipsis slot
const topCount = Math.ceil(MAX_DRAWN / 2);
const columns = layers.map((d) => {
  const truncated = d[UNITS] > MAX_DRAWN;
  const drawn = truncated ? MAX_DRAWN : d[UNITS];
  const slots = truncated ? MAX_DRAWN + 1 : drawn;
  const slotIndex = d3.range(drawn).map((i) => (truncated && i >= topCount ? i + 1 : i));
  return { d, truncated, drawn, slots, slotIndex };
});
const maxSlots = d3.max(columns, (c) => c.slots);
const step = ih / maxSlots;
const radius = Math.min(step * 0.36, 26);

const x = d3.scalePoint().domain(columns.map((_, i) => i)).range([0, iw]).padding(0.5);
const slotY = (c, s) => ih / 2 + (s - (c.slots - 1) / 2) * step;
columns.forEach((c, i) => {
  c.x = x(i);
  c.nodes = c.slotIndex.map((s) => ({ x: c.x, y: slotY(c, s) }));
});

const types = [...new Set(layers.map((d) => d[LAYER_TYPE]))];
const color = d3.scaleOrdinal().domain(types).range(t.palette);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Links: every drawn unit to every drawn unit of the next layer, behind the circles
const links = d3.pairs(columns).flatMap(([a, b]) => a.nodes.flatMap((s) => b.nodes.map((e) => [s, e])));
const linkWidth = links.length > 300 ? 0.7 : 1.1;
g.append("g")
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.28)
  .attr("stroke-width", linkWidth)
  .selectAll("line")
  .data(links)
  .join("line")
  .attr("x1", ([s]) => s.x)
  .attr("y1", ([s]) => s.y)
  .attr("x2", ([, e]) => e.x)
  .attr("y2", ([, e]) => e.y);

// Units
const columnGroups = g.selectAll("g.layer").data(columns).join("g").attr("class", "layer");
columnGroups
  .selectAll("circle")
  .data((c) => c.nodes.map((n) => ({ ...n, fill: color(c.d[LAYER_TYPE]) })))
  .join("circle")
  .attr("cx", (n) => n.x)
  .attr("cy", (n) => n.y)
  .attr("r", radius)
  .attr("fill", (n) => n.fill)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// Vertical ellipsis in the gap of a truncated layer
columnGroups
  .filter((c) => c.truncated)
  .selectAll("circle.dot")
  .data((c) => [-1, 0, 1].map((k) => ({ x: c.x, y: slotY(c, topCount) + k * step * 0.26 })))
  .join("circle")
  .attr("class", "dot")
  .attr("cx", (p) => p.x)
  .attr("cy", (p) => p.y)
  .attr("r", Math.max(radius * 0.16, 2.5))
  .attr("fill", t.ink);

// Layer labels above each column: name, true unit count, activation
const fmt = d3.format(",");
const labelBase = ih / 2 - ((maxSlots - 1) / 2) * step - radius - 22;
const labels = columnGroups
  .append("text")
  .attr("x", (c) => c.x)
  .attr("y", labelBase - 52)
  .attr("text-anchor", "middle");
labels
  .append("tspan")
  .attr("x", (c) => c.x)
  .attr("fill", t.ink)
  .style("font-size", "19px")
  .style("font-weight", "600")
  .text((c) => c.d[LAYER_NAME]);
labels
  .append("tspan")
  .attr("x", (c) => c.x)
  .attr("dy", 26)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((c) => `${fmt(c.d[UNITS])} ${c.d[UNITS] === 1 ? "unit" : "units"}`);
labels
  .append("tspan")
  .attr("x", (c) => c.x)
  .attr("dy", 24)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("font-style", "italic")
  .text((c) => c.d[ACTIVATION] ?? "");

// Legend: layer type colors
const legendLabel = (type) => `${String(type).charAt(0).toUpperCase()}${String(type).slice(1)} layer`;
const legend = svg.append("g").attr("transform", `translate(${width / 2},${height - 48})`);
const itemWidth = 190;
const items = legend
  .selectAll("g")
  .data(types)
  .join("g")
  .attr("transform", (_, i) => `translate(${(i - (types.length - 1) / 2) * itemWidth - 50},0)`);
items.append("circle").attr("r", 11).attr("fill", (d) => color(d));
items
  .append("text")
  .attr("x", 20)
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(legendLabel);

// Title and architecture summary
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("network-neural-feedforward · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text(`${layers.length - 1} fully connected layers · ${layers.map((d) => fmt(d[UNITS])).join(" → ")} units`);
