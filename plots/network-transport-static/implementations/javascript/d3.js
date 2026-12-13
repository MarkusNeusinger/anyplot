// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 50, bottom: 95, left: 50 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your table's column names
const SOURCE = "Source station"; // role: source
const TARGET = "Target station"; // role: target
const ROUTE_ID = "Route"; // role: route_id
const DEPARTURE = "Departure"; // role: departure_time
const ARRIVAL = "Arrival"; // role: arrival_time
const SOURCE_X = "Source x"; // role: source_x
const SOURCE_Y = "Source y"; // role: source_y
const TARGET_X = "Target x"; // role: target_x
const TARGET_Y = "Target y"; // role: target_y
const ROUTE_TYPE = "Route type"; // role: route_type

// Data: regional rail network, one row per route (fixed layout, no force simulation)
const data = [
  { [SOURCE]: "Central Station", [TARGET]: "North Junction", [ROUTE_ID]: "RE1", [DEPARTURE]: "08:00", [ARRIVAL]: "08:20", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 500, [TARGET_Y]: 90, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "North Junction", [TARGET]: "Central Station", [ROUTE_ID]: "RE1", [DEPARTURE]: "08:35", [ARRIVAL]: "08:55", [SOURCE_X]: 500, [SOURCE_Y]: 90, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Central Station", [TARGET]: "Lakeside", [ROUTE_ID]: "RE2", [DEPARTURE]: "08:05", [ARRIVAL]: "08:32", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 220, [TARGET_Y]: 160, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Lakeside", [TARGET]: "Central Station", [ROUTE_ID]: "RE2", [DEPARTURE]: "08:40", [ARRIVAL]: "09:07", [SOURCE_X]: 220, [SOURCE_Y]: 160, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Central Station", [TARGET]: "Riverside", [ROUTE_ID]: "RE3", [DEPARTURE]: "08:10", [ARRIVAL]: "08:38", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 830, [TARGET_Y]: 210, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Riverside", [TARGET]: "Central Station", [ROUTE_ID]: "RE3", [DEPARTURE]: "08:45", [ARRIVAL]: "09:13", [SOURCE_X]: 830, [SOURCE_Y]: 210, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Central Station", [TARGET]: "Eastgate", [ROUTE_ID]: "IC10", [DEPARTURE]: "08:00", [ARRIVAL]: "08:22", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 900, [TARGET_Y]: 330, [ROUTE_TYPE]: "express" },
  { [SOURCE]: "Eastgate", [TARGET]: "Central Station", [ROUTE_ID]: "IC10", [DEPARTURE]: "08:30", [ARRIVAL]: "08:52", [SOURCE_X]: 900, [SOURCE_Y]: 330, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "express" },
  { [SOURCE]: "Central Station", [TARGET]: "Eastgate", [ROUTE_ID]: "RE6", [DEPARTURE]: "08:15", [ARRIVAL]: "08:45", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 900, [TARGET_Y]: 330, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Central Station", [TARGET]: "Westfield", [ROUTE_ID]: "S1", [DEPARTURE]: "08:15", [ARRIVAL]: "08:28", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 130, [TARGET_Y]: 330, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Westfield", [TARGET]: "Central Station", [ROUTE_ID]: "S1", [DEPARTURE]: "08:35", [ARRIVAL]: "08:48", [SOURCE_X]: 130, [SOURCE_Y]: 330, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Central Station", [TARGET]: "Southport", [ROUTE_ID]: "S2", [DEPARTURE]: "08:20", [ARRIVAL]: "08:42", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 320, [TARGET_Y]: 520, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Southport", [TARGET]: "Central Station", [ROUTE_ID]: "S2", [DEPARTURE]: "08:50", [ARRIVAL]: "09:12", [SOURCE_X]: 320, [SOURCE_Y]: 520, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Central Station", [TARGET]: "Harborview", [ROUTE_ID]: "RE4", [DEPARTURE]: "08:25", [ARRIVAL]: "08:53", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 680, [TARGET_Y]: 520, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Harborview", [TARGET]: "Central Station", [ROUTE_ID]: "RE4", [DEPARTURE]: "09:00", [ARRIVAL]: "09:28", [SOURCE_X]: 680, [SOURCE_Y]: 520, [TARGET_X]: 500, [TARGET_Y]: 330, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Central Station", [TARGET]: "Millbrook", [ROUTE_ID]: "S3", [DEPARTURE]: "08:30", [ARRIVAL]: "08:40", [SOURCE_X]: 500, [SOURCE_Y]: 330, [TARGET_X]: 500, [TARGET_Y]: 600, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "North Junction", [TARGET]: "Greenwood", [ROUTE_ID]: "RE5", [DEPARTURE]: "08:40", [ARRIVAL]: "08:58", [SOURCE_X]: 500, [SOURCE_Y]: 90, [TARGET_X]: 760, [TARGET_Y]: 60, [ROUTE_TYPE]: "regional" },
  { [SOURCE]: "Greenwood", [TARGET]: "Airport", [ROUTE_ID]: "IC11", [DEPARTURE]: "09:05", [ARRIVAL]: "09:22", [SOURCE_X]: 760, [SOURCE_Y]: 60, [TARGET_X]: 1040, [TARGET_Y]: 140, [ROUTE_TYPE]: "express" },
  { [SOURCE]: "North Junction", [TARGET]: "Lakeside", [ROUTE_ID]: "S4", [DEPARTURE]: "08:50", [ARRIVAL]: "09:05", [SOURCE_X]: 500, [SOURCE_Y]: 90, [TARGET_X]: 220, [TARGET_Y]: 160, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Westfield", [TARGET]: "Oldtown", [ROUTE_ID]: "S5", [DEPARTURE]: "08:45", [ARRIVAL]: "08:58", [SOURCE_X]: 130, [SOURCE_Y]: 330, [TARGET_X]: 20, [TARGET_Y]: 560, [ROUTE_TYPE]: "local" },
  { [SOURCE]: "Oldtown", [TARGET]: "Westfield", [ROUTE_ID]: "S5", [DEPARTURE]: "09:05", [ARRIVAL]: "09:18", [SOURCE_X]: 20, [SOURCE_Y]: 560, [TARGET_X]: 130, [TARGET_Y]: 330, [ROUTE_TYPE]: "local" },
];

// Plot: reads only data and the constants above
// Stations: the distinct values of source and target, at their provided coordinates
// (a row without both endpoints, their coordinates and a route type cannot be drawn and is skipped)
const rows = data.filter((d) =>
  [SOURCE, TARGET, SOURCE_X, SOURCE_Y, TARGET_X, TARGET_Y, ROUTE_TYPE].every((c) => d[c] != null),
);
const stations = [];
for (const d of rows) {
  for (const [name, x, y] of [
    [d[SOURCE], d[SOURCE_X], d[SOURCE_Y]],
    [d[TARGET], d[TARGET_X], d[TARGET_Y]],
  ]) {
    if (!stations.some((s) => s.id === name)) stations.push({ id: name, label: name, x, y });
  }
}
const routes = rows.map((d) => ({
  source: d[SOURCE],
  target: d[TARGET],
  routeId: d[ROUTE_ID],
  dep: d[DEPARTURE],
  arr: d[ARRIVAL],
  type: d[ROUTE_TYPE],
}));

const routeTypes = Array.from(new Set(routes.map((r) => r.type)));
const typeColor = Object.fromEntries(routeTypes.map((k, i) => [k, t.palette[i]]));
const typeLabel = Object.fromEntries(routeTypes.map((k) => [k, k.charAt(0).toUpperCase() + k.slice(1)]));
const nodeRadius = 32;

// --- Layout: map data coordinates into the drawing area, aspect preserved --
// (a single uniform `scale` keeps xScale/yScale slopes equal, so d3.scaleLinear
// can be used for both axes without distorting the network's shape)
const stationById = new Map(stations.map((s) => [s.id, s]));
const xExtent = d3.extent(stations, (d) => d.x);
const yExtent = d3.extent(stations, (d) => d.y);
const dataW = xExtent[1] - xExtent[0];
const dataH = yExtent[1] - yExtent[0];
const pad = nodeRadius + 45;
const scale = Math.min((iw - 2 * pad) / dataW, (ih - 2 * pad) / dataH);
const offsetX = (iw - dataW * scale) / 2;
const offsetY = (ih - dataH * scale) / 2;
const xScale = d3.scaleLinear().domain(xExtent).range([offsetX, offsetX + dataW * scale]);
const yScale = d3.scaleLinear().domain(yExtent).range([offsetY, offsetY + dataH * scale]);
for (const s of stations) {
  s.cx = xScale(s.x);
  s.cy = yScale(s.y);
}

// --- SVG mount --------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height)
  .style("font-family", "'Inter', 'Helvetica Neue', Arial, sans-serif");
const defs = svg.append("defs");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// arrowhead markers, one per route type color
for (const [key, color] of Object.entries(typeColor)) {
  defs
    .append("marker")
    .attr("id", `arrow-${key}`)
    .attr("viewBox", "0 -5 10 10")
    .attr("refX", 9)
    .attr("refY", 0)
    .attr("markerWidth", 7)
    .attr("markerHeight", 7)
    .attr("orient", "auto")
    .append("path")
    .attr("d", "M0,-5L10,0L0,5")
    .attr("fill", color);
}

// --- Station nodes (drawn first so their footprint can repel edge labels;
// raised above the edges/labels layers at the very end for correct z-order) --
const nodeLayer = g.append("g").attr("class", "nodes");
const nodeObstacles = [];

const nodeCircles = nodeLayer
  .selectAll("circle.station")
  .data(stations)
  .join("circle")
  .attr("class", "station")
  .attr("cx", (d) => d.cx)
  .attr("cy", (d) => d.cy)
  .attr("r", nodeRadius)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.ink)
  .attr("stroke-width", 3);
nodeCircles.append("title").text((d) => d.label);
stations.forEach((s) => nodeObstacles.push({ x: s.cx, y: s.cy, hw: nodeRadius + 10, hh: nodeRadius + 10 }));

const nodeLabelGroups = nodeLayer
  .selectAll("g.station-label")
  .data(stations)
  .join("g")
  .attr("class", "station-label")
  .attr("transform", (d) => `translate(${d.cx},${d.cy + nodeRadius + 22})`);
nodeLabelGroups
  .append("text")
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .style("font-size", "15px")
  .style("font-weight", "600")
  .attr("fill", t.ink)
  .text((d) => d.label);
nodeLabelGroups.each(function (d) {
  const group = d3.select(this);
  const bbox = group.select("text").node().getBBox();
  group
    .insert("rect", "text")
    .attr("x", bbox.x - 6)
    .attr("y", bbox.y - 3)
    .attr("width", bbox.width + 12)
    .attr("height", bbox.height + 6)
    .attr("rx", 4)
    .attr("fill", t.pageBg)
    .attr("opacity", 0.85);
  nodeObstacles.push({ x: d.cx, y: d.cy + nodeRadius + 22, hw: bbox.width / 2 + 8, hh: bbox.height / 2 + 5 });
});

// --- Group routes by unordered station pair, so parallel routes fan out;
// trim endpoints so each path (and arrowhead) stops at the node's edge -----
const trim = (p, towards) => {
  const vx = towards.x - p.x;
  const vy = towards.y - p.y;
  const len = Math.sqrt(vx * vx + vy * vy) || 1;
  return { x: p.x + (vx / len) * nodeRadius, y: p.y + (vy / len) * nodeRadius };
};

const pairGroups = d3.group(routes, (r) => [r.source, r.target].sort().join("|"));
const routeGeometry = [];
for (const [key, group] of pairGroups) {
  const [aId, bId] = key.split("|");
  const a = stationById.get(aId);
  const b = stationById.get(bId);
  const dx = b.cx - a.cx;
  const dy = b.cy - a.cy;
  const dist = Math.sqrt(dx * dx + dy * dy) || 1;
  const nx = -dy / dist;
  const ny = dx / dist;
  const step = 46;

  group.forEach((route, i) => {
    const offset = (i - (group.length - 1) / 2) * step;
    const src = stationById.get(route.source);
    const tgt = stationById.get(route.target);
    const mid = { x: (src.cx + tgt.cx) / 2 + nx * offset, y: (src.cy + tgt.cy) / 2 + ny * offset };
    const start = trim({ x: src.cx, y: src.cy }, mid);
    const end = trim({ x: tgt.cx, y: tgt.cy }, mid);
    // label anchored at the curve's midpoint (t=0.5 on the quadratic Bezier);
    // exact placement is resolved below by the collision-avoidance pass, since
    // labels from unrelated edges meeting at the same hub can also collide
    const labelPoint = { x: 0.25 * src.cx + 0.5 * mid.x + 0.25 * tgt.cx, y: 0.25 * src.cy + 0.5 * mid.y + 0.25 * tgt.cy };
    routeGeometry.push({ route, src, tgt, start, mid, end, labelPoint });
  });
}

const edgeLayer = g.append("g").attr("class", "edges");
const edgePaths = edgeLayer
  .selectAll("path.route")
  .data(routeGeometry)
  .join("path")
  .attr("class", "route")
  .attr("d", (d) => `M${d.start.x},${d.start.y} Q${d.mid.x},${d.mid.y} ${d.end.x},${d.end.y}`)
  .attr("fill", "none")
  .attr("stroke", (d) => typeColor[d.route.type])
  .attr("stroke-width", 3)
  .attr("stroke-linecap", "round")
  .attr("marker-end", (d) => `url(#arrow-${d.route.type})`);
edgePaths
  .append("title")
  .text((d) => `${d.route.routeId}: ${d.src.label} → ${d.tgt.label} (${d.route.dep} → ${d.route.arr})`);

const edgeLabelLayer = g.append("g").attr("class", "edge-labels");
const edgeLabelGroups = edgeLabelLayer
  .selectAll("g.edge-label")
  .data(routeGeometry)
  .join("g")
  .attr("class", "edge-label");
edgeLabelGroups
  .append("text")
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text((d) => `${d.route.routeId} | ${d.route.dep} → ${d.route.arr}`);

const edgeLabels = [];
edgeLabelGroups.each(function (d) {
  const group = d3.select(this);
  const bbox = group.select("text").node().getBBox();
  group
    .insert("rect", "text")
    .attr("x", bbox.x - 5)
    .attr("y", bbox.y - 3)
    .attr("width", bbox.width + 10)
    .attr("height", bbox.height + 6)
    .attr("rx", 4)
    .attr("fill", t.elevatedBg)
    .attr("opacity", 0.92);
  edgeLabels.push({ el: group, x: d.labelPoint.x, y: d.labelPoint.y, hw: bbox.width / 2 + 6, hh: bbox.height / 2 + 4 });
});

// declutter: nudge apart any edge labels whose padded boxes still overlap —
// happens when several edges from the same hub meet at similar angles — and
// push edge labels away from the (fixed) station circles/labels they land on.
// Run as separate phases (not interleaved) so obstacle pushes can't undo a
// pairwise fix (or vice versa) before the system settles.
const declutterPairs = () => {
  for (let iter = 0; iter < 60; iter += 1) {
    for (let i = 0; i < edgeLabels.length; i += 1) {
      for (let j = i + 1; j < edgeLabels.length; j += 1) {
        const p = edgeLabels[i];
        const q = edgeLabels[j];
        const dx = q.x - p.x || 1;
        const dy = q.y - p.y || 1;
        const overlapX = p.hw + q.hw - Math.abs(dx);
        const overlapY = p.hh + q.hh - Math.abs(dy);
        if (overlapX > 0 && overlapY > 0) {
          if (overlapX < overlapY) {
            const shift = (overlapX / 2) * Math.sign(dx);
            p.x -= shift;
            q.x += shift;
          } else {
            const shift = (overlapY / 2) * Math.sign(dy);
            p.y -= shift;
            q.y += shift;
          }
        }
      }
    }
  }
};
const declutterObstacles = () => {
  for (let iter = 0; iter < 20; iter += 1) {
    for (const p of edgeLabels) {
      for (const obstacle of nodeObstacles) {
        const dx = p.x - obstacle.x || 1;
        const dy = p.y - obstacle.y || 1;
        const overlapX = p.hw + obstacle.hw - Math.abs(dx);
        const overlapY = p.hh + obstacle.hh - Math.abs(dy);
        if (overlapX > 0 && overlapY > 0) {
          if (overlapX < overlapY) {
            p.x += overlapX * Math.sign(dx);
          } else {
            p.y += overlapY * Math.sign(dy);
          }
        }
      }
    }
  }
};
for (let round = 0; round < 5; round += 1) {
  declutterPairs();
  declutterObstacles();
}

for (const label of edgeLabels) {
  label.el.attr("transform", `translate(${label.x},${label.y})`);
}
nodeLayer.raise();

// --- Legend: route type -> color, centered below the network ----------------
const legendItems = Object.keys(typeColor);
const legendGap = 220;
const legendStartX = width / 2 - ((legendItems.length - 1) * legendGap) / 2;
const legendY = height - 46;
const legend = svg.append("g").attr("class", "legend");
legendItems.forEach((key, i) => {
  const lx = legendStartX + i * legendGap;
  legend
    .append("line")
    .attr("x1", lx)
    .attr("x2", lx + 36)
    .attr("y1", legendY)
    .attr("y2", legendY)
    .attr("stroke", typeColor[key])
    .attr("stroke-width", 4)
    .attr("stroke-linecap", "round");
  legend
    .append("text")
    .attr("x", lx + 48)
    .attr("y", legendY)
    .attr("dominant-baseline", "middle")
    .style("font-size", "15px")
    .attr("fill", t.inkSoft)
    .text(typeLabel[key]);
});

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .style("font-size", "26px")
  .style("font-weight", "600")
  .attr("fill", t.ink)
  .text("network-transport-static · javascript · d3 · anyplot.ai");
