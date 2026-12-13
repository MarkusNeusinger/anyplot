// anyplot.ai
// radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const ITEM = "Innovation"; // role: name
const SECTOR = "Sector"; // role: sector
const RING = "Time horizon"; // role: ring

// Data: one record per innovation; rings run inner -> outer and sectors left -> right in order of appearance
const data = [
  { [ITEM]: "LLM Copilots", [SECTOR]: "AI & ML", [RING]: "Now" },
  { [ITEM]: "Retrieval-Augmented Search", [SECTOR]: "AI & ML", [RING]: "Now" },
  { [ITEM]: "Multi-Agent Orchestration", [SECTOR]: "AI & ML", [RING]: "Near-Term" },
  { [ITEM]: "On-Device Small Models", [SECTOR]: "AI & ML", [RING]: "Near-Term" },
  { [ITEM]: "Neuromorphic Chips", [SECTOR]: "AI & ML", [RING]: "Mid-Term" },
  { [ITEM]: "Artificial General Intelligence", [SECTOR]: "AI & ML", [RING]: "Future" },

  { [ITEM]: "Serverless Data Platforms", [SECTOR]: "Infrastructure", [RING]: "Now" },
  { [ITEM]: "Edge Computing Mesh", [SECTOR]: "Infrastructure", [RING]: "Near-Term" },
  { [ITEM]: "Confidential Computing", [SECTOR]: "Infrastructure", [RING]: "Near-Term" },
  { [ITEM]: "Quantum-Safe Networking", [SECTOR]: "Infrastructure", [RING]: "Mid-Term" },
  { [ITEM]: "6G Standards", [SECTOR]: "Infrastructure", [RING]: "Future" },
  { [ITEM]: "Space-Based Data Centers", [SECTOR]: "Infrastructure", [RING]: "Future" },

  { [ITEM]: "Grid-Scale Battery Storage", [SECTOR]: "Sustainability", [RING]: "Now" },
  { [ITEM]: "Green Hydrogen Fuel", [SECTOR]: "Sustainability", [RING]: "Near-Term" },
  { [ITEM]: "Direct Air Capture", [SECTOR]: "Sustainability", [RING]: "Near-Term" },
  { [ITEM]: "Solar Perovskite Cells", [SECTOR]: "Sustainability", [RING]: "Mid-Term" },
  { [ITEM]: "Circular Packaging Materials", [SECTOR]: "Sustainability", [RING]: "Mid-Term" },
  { [ITEM]: "Fusion Power Plants", [SECTOR]: "Sustainability", [RING]: "Future" },

  { [ITEM]: "mRNA Therapeutics", [SECTOR]: "Biotech", [RING]: "Now" },
  { [ITEM]: "CRISPR Gene Editing", [SECTOR]: "Biotech", [RING]: "Near-Term" },
  { [ITEM]: "Organ-on-a-Chip Testing", [SECTOR]: "Biotech", [RING]: "Near-Term" },
  { [ITEM]: "Synthetic Biology Platforms", [SECTOR]: "Biotech", [RING]: "Mid-Term" },
  { [ITEM]: "Lab-Grown Organ Transplants", [SECTOR]: "Biotech", [RING]: "Future" },
  { [ITEM]: "Longevity Gene Therapies", [SECTOR]: "Biotech", [RING]: "Future" },
];

// Plot: reads only data and the constants above
// --- Layout: upper half-circle (180°), flat diameter down, dome up --------
const cx = width / 2;
const rInner = 150;
const rOuter = 540;
const cy = 110 + rOuter;

// Rings (inner -> outer) and sectors (left -> right) come from the records.
const ringNames = Array.from(new Set(data.map((d) => d[RING])));
const sectorNames = Array.from(new Set(data.map((d) => d[SECTOR])));
const ringScale = d3.scaleLinear().domain([0, ringNames.length]).range([rInner, rOuter]);
const ringBounds = d3.range(ringNames.length + 1).map(ringScale);
const rings = ringNames.map((name, i) => ({ name, inner: ringBounds[i], outer: ringBounds[i + 1] }));

const symbolTypes = [d3.symbolCircle, d3.symbolSquare, d3.symbolTriangle, d3.symbolDiamond, d3.symbolCross, d3.symbolStar];
const sectorStep = 180 / sectorNames.length;
const sectors = sectorNames.map((name, i) => ({
  name,
  start: -90 + i * sectorStep,
  end: -90 + (i + 1) * sectorStep,
  mid: -90 + (i + 0.5) * sectorStep,
  symbol: symbolTypes[i % symbolTypes.length],
}));

// Sector -> palette color, via d3's ordinal scale (idiomatic categorical mapping).
const colorScale = d3.scaleOrdinal(sectorNames, t.palette);

// Every item within a sector gets a distinct angular offset, even across
// different rings — reusing one would put two items on the exact same ray
// from the center, and the label-collision pass below pushes labels outward
// *along their own ray*, so a repeated offset would drive an inner item's
// label straight into an outer item on the same ray. Items sharing a
// ring + sector cell are spread in radius.
const items = data.map((d) => ({ name: d[ITEM], sector: sectorNames.indexOf(d[SECTOR]), ring: ringNames.indexOf(d[RING]) }));
sectors.forEach((_, s) => {
  const inSector = items.filter((d) => d.sector === s);
  const offsetStep = Math.min(7, 36 / Math.max(inSector.length - 1, 1));
  inSector.forEach((d, k) => (d.offset = (k - (inSector.length - 1) / 2) * offsetStep));
});
rings.forEach((_, r) =>
  sectors.forEach((_, s) => {
    const cell = items.filter((d) => d.ring === r && d.sector === s);
    cell.forEach((d, k) => (d.frac = cell.length > 1 ? 0.35 + (0.3 * k) / (cell.length - 1) : 0.5));
  }),
);

// d3.arc's angle convention (0 = up, clockwise) matches this helper directly.
const toRad = (deg) => (deg * Math.PI) / 180;
const polar = (deg, r) => [cx + r * Math.sin(toRad(deg)), cy - r * Math.cos(toRad(deg))];

items.forEach((d) => {
  const ring = rings[d.ring];
  d.angle = sectors[d.sector].mid + d.offset;
  d.radius = d3.scaleLinear().domain([0, 1]).range([ring.inner, ring.outer])(d.frac);
  [d.x, d.y] = polar(d.angle, d.radius);
  // Nudges applied by the collision-avoidance pass below: labelPush moves the
  // label further from center along its ray; labelAngleAdj additionally
  // rotates it a few degrees — signed per-conflict (see `nudge` below) so it
  // moves away from whatever it's actually overlapping, not a fixed sector
  // direction (two items on the same side of a sector's mid-line must be
  // free to spread apart from *each other*, not both toward the same edge).
  d.labelPush = 0;
  d.labelAngleAdj = 0;
});

// A label's marker anchors its data point; the label text itself may drift
// further out along the same angle (never sideways into a neighbor's arc).
const labelSide = (angle) => (angle <= -18 ? -1 : angle >= 18 ? 1 : 0);
const labelPos = (d) => {
  const side = labelSide(d.angle);
  const [px, py] = polar(d.angle + d.labelAngleAdj, d.radius + d.labelPush);
  return {
    x: px + side * 12,
    y: py + (side !== 0 ? 4 : -16),
    anchor: side < 0 ? "end" : side > 0 ? "start" : "middle",
  };
};

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const chart = svg.append("g");

// --- Ring background bands (alternating, purely structural) -----------------
const bandArc = d3.arc().startAngle(-Math.PI / 2).endAngle(Math.PI / 2);
chart
  .selectAll("path.band")
  .data(rings)
  .join("path")
  .attr("class", "band")
  .attr("transform", `translate(${cx},${cy})`)
  .attr("d", (d) => bandArc.innerRadius(d.inner).outerRadius(d.outer)())
  .attr("fill", t.ink)
  .attr("fill-opacity", (d, i) => (i % 2 === 0 ? 0.05 : 0));

// --- Ring boundary lines ------------------------------------------------------
const boundaryArc = d3.arc().startAngle(-Math.PI / 2).endAngle(Math.PI / 2);
const boundaries = ringBounds;
chart
  .selectAll("path.boundary")
  .data(boundaries)
  .join("path")
  .attr("class", "boundary")
  .attr("transform", `translate(${cx},${cy})`)
  .attr("d", (r) => boundaryArc.innerRadius(r - 1).outerRadius(r + 1)())
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.4);

// --- Sector divider lines -----------------------------------------------------
chart
  .selectAll("line.divider")
  .data(sectors.flatMap((s) => [s.start, s.end]).filter((v, i, a) => a.indexOf(v) === i))
  .join("line")
  .attr("class", "divider")
  .attr("x1", (deg) => polar(deg, rInner)[0])
  .attr("y1", (deg) => polar(deg, rInner)[1])
  .attr("x2", (deg) => polar(deg, rOuter)[0])
  .attr("y2", (deg) => polar(deg, rOuter)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// --- Ring-name labels directly on the rings, sitting on the flat diameter --
// Every ring's items leave the -90deg edge clear except "Now" (whose AI & ML
// item sits at -85.5deg); "Now" uses the +90deg edge instead, where the
// nearest item (Biotech, ring "Now") is 40deg+ away. The other three rings
// all keep 18deg+ of clearance at -90deg, so they share that side.
chart
  .selectAll("text.ring-label")
  .data(rings)
  .join("text")
  .attr("class", "ring-label")
  .attr("x", (d, i) => polar(i === 0 ? 90 : -90, (d.inner + d.outer) / 2)[0])
  .attr("y", (d, i) => polar(i === 0 ? 90 : -90, (d.inner + d.outer) / 2)[1])
  .attr("text-anchor", "middle")
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .style("stroke", t.pageBg)
  .style("stroke-width", "4px")
  .text((d) => d.name);

// --- Sector header labels along the outer edge --------------------------------
chart
  .selectAll("text.sector-label")
  .data(sectors)
  .join("text")
  .attr("class", "sector-label")
  .attr("x", (d) => polar(d.mid, rOuter + 40)[0])
  .attr("y", (d) => polar(d.mid, rOuter + 40)[1])
  .attr("text-anchor", (d) => (d.mid <= -45 ? "start" : d.mid >= 45 ? "end" : "middle"))
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "600")
  .text((d) => d.name);

// --- Item markers --------------------------------------------------------------
const symbolGen = d3.symbol().size(300);
chart
  .selectAll("path.marker")
  .data(items)
  .join("path")
  .attr("class", "marker")
  .attr("transform", (d) => `translate(${d.x},${d.y})`)
  .attr("d", (d) => symbolGen.type(sectors[d.sector].symbol)())
  .attr("fill", (d) => colorScale(sectors[d.sector].name))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Item labels -----------------------------------------------------------
const itemLabels = chart
  .selectAll("text.item-label")
  .data(items)
  .join("text")
  .attr("class", "item-label")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("paint-order", "stroke")
  .style("stroke", t.pageBg)
  .style("stroke-width", "4px")
  .text((d) => d.name);

const applyLabelPos = () =>
  itemLabels.each(function (d) {
    const p = labelPos(d);
    d3.select(this).attr("x", p.x).attr("y", p.y).attr("text-anchor", p.anchor);
  });
applyLabelPos();

// Collision avoidance: real getBBox() measurement (this runs in an actual
// browser, not jsdom) beats guessing text widths from character counts. Any
// label overlapping another label OR a neighboring item's marker gets nudged
// outward and a few degrees sideways (capped below, never far enough to
// cross a sector divider). Markers never move, so their boxes are fixed.
const boxesOverlap = (a, b, pad = 3) =>
  a.x < b.x + b.width + pad &&
  b.x < a.x + a.width + pad &&
  a.y < b.y + b.height + pad &&
  b.y < a.y + a.height + pad;
// Build marker boxes from the known data coordinates rather than getBBox():
// each <path> carries its position via a `transform="translate(...)"`, and
// getBBox() reports the LOCAL (pre-transform) box — i.e. centered on the
// origin for every marker alike — so it can't be used for hit-testing here.
const markerHalf = 15; // symbol size 300 -> ~20px across, plus stroke/halo
const markerBoxes = items.map((d) => ({
  x: d.x - markerHalf,
  y: d.y - markerHalf,
  width: markerHalf * 2,
  height: markerHalf * 2,
}));
// Capped well under the ring spacing (~95px) so a label can clear a
// same-ring neighbor but never leapfrogs into the next ring's territory.
// The angular nudge is capped small (8°) so it can separate close same-ring
// neighbors without drifting far enough to cross a sector divider.
const maxPush = 60;
const maxSpread = 12;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
// `awayFromAngle` is the conflicting element's angle: d rotates away from it
// specifically, so two items sharing a side of the sector's mid-line spread
// apart from *each other* instead of both drifting toward the same edge.
const nudge = (d, awayFromAngle) => {
  const canPush = d.labelPush < maxPush;
  const canSpread = Math.abs(d.labelAngleAdj) < maxSpread;
  if (!canPush && !canSpread) return false;
  if (canPush) d.labelPush = Math.min(d.labelPush + 8, maxPush);
  if (canSpread) {
    const dir = Math.sign(d.angle - awayFromAngle) || (d.offset < 0 ? -1 : 1);
    d.labelAngleAdj = clamp(d.labelAngleAdj + dir * 1.5, -maxSpread, maxSpread);
  }
  return true;
};
for (let iter = 0; iter < 40; iter++) {
  const boxes = itemLabels.nodes().map((n) => n.getBBox());
  let moved = false;
  for (let i = 0; i < boxes.length; i++) {
    for (let j = i + 1; j < boxes.length; j++) {
      if (boxesOverlap(boxes[i], boxes[j])) {
        moved = nudge(items[j], items[i].angle) || moved;
      }
    }
    for (let k = 0; k < markerBoxes.length; k++) {
      if (k !== i && boxesOverlap(boxes[i], markerBoxes[k])) {
        moved = nudge(items[i], items[k].angle) || moved;
      }
    }
  }
  if (!moved) break;
  applyLabelPos();
}

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("radar-innovation-timeline · javascript · d3 · anyplot.ai");

// --- Legend: sector color + marker shape key, centered under the dome ------
const legend = svg.append("g");
const legendItems = legend
  .selectAll("g.legend-item")
  .data(sectors)
  .join("g")
  .attr("class", "legend-item");

legendItems
  .append("path")
  .attr("d", (d) => d3.symbol().type(d.symbol).size(220)())
  .attr("fill", (d) => colorScale(d.name))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

legendItems
  .append("text")
  .attr("x", 16)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d.name);

// Measure each item's rendered width (real browser layout) and center the row —
// works for any row of <g> items, reused below for the time-horizon key.
const centerRow = (rowItems, y, gap) => {
  const widths = rowItems.nodes().map((node) => node.getBBox().width);
  const totalWidth = widths.reduce((sum, w) => sum + w, 0) + gap * (widths.length - 1);
  let cursor = cx - totalWidth / 2;
  rowItems.each(function (d, i) {
    d3.select(this).attr("transform", `translate(${cursor},${y})`);
    cursor += widths[i] + gap;
  });
};
centerRow(legendItems, cy + 160, 44);

// --- Time-horizon key: ring names, in near-to-far order --------------------
const ringKeyItems = svg
  .append("g")
  .selectAll("g.ring-key-item")
  .data(rings)
  .join("g")
  .attr("class", "ring-key-item");

ringKeyItems
  .append("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text((d) => d.name);

centerRow(ringKeyItems, cy + 110, 40);
