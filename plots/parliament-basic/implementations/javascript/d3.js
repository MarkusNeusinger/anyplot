// anyplot.ai
// parliament-basic: Parliament Seat Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PARTY = "Party";  // role: party
const SEATS = "Seats";  // role: seats

// Data: replace this block with your own records, one party per row, in the
// order the blocks follow across the chamber (made-up parties and counts)
const data = [
  { [PARTY]: "Harbor Union", [SEATS]: 42 },
  { [PARTY]: "Ridge Alliance", [SEATS]: 96 },
  { [PARTY]: "Meadow League", [SEATS]: 58 },
  { [PARTY]: "Summit Bloc", [SEATS]: 36 },
  { [PARTY]: "Ember Party", [SEATS]: 121 },
  { [PARTY]: "Tidal Front", [SEATS]: 47 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SEATS] != null && d[SEATS] > 0);
const color = d3.scaleOrdinal().domain(rows.map((d) => d[PARTY])).range(t.palette);
const totalSeats = d3.sum(rows, (d) => d[SEATS]);
const majority = Math.floor(totalSeats / 2) + 1;

// Layout geometry
const margin = { top: 100, bottom: 200, left: 70, right: 70 };
const plotW = width - margin.left - margin.right;
const plotH = height - margin.top - margin.bottom;
const cx = width / 2;
const cy = margin.top + plotH; // flat baseline of the semicircle

const rMax = Math.min(plotW / 2, plotH) - 40;
const rMin = rMax * 0.38;

// Concentric arcs: a row count that keeps seats per row legible, rows spaced
// evenly in radius between rMin and rMax.
const numRows = Math.max(4, Math.min(9, Math.round(Math.sqrt(totalSeats / 9))));
const radii = d3.range(numRows).map((k) => rMin + (k * (rMax - rMin)) / (numRows - 1));

// Seats per row proportional to the row's circumference, largest-remainder
// rounding so the row totals sum exactly to totalSeats.
const rawCounts = radii.map((r) => (r / d3.sum(radii)) * totalSeats);
const rowCounts = rawCounts.map(Math.floor);
const remainderOrder = d3.range(numRows)
  .sort((a, b) => (rawCounts[b] - rowCounts[b]) - (rawCounts[a] - rowCounts[a]));
const deficit = totalSeats - d3.sum(rowCounts);
for (let k = 0; k < deficit; k++) rowCounts[remainderOrder[k]] += 1;

// One seat radius for every seat, bounded by the tightest row so no dots touch.
const anglePad = 0.05 * Math.PI;
const seatRadius = d3.min(radii, (r, k) => (r * (Math.PI - 2 * anglePad)) / rowCounts[k] / 2.4);

// Seat slots: one per row position, angle sweeping left (pi) to right (0)
const slots = radii.flatMap((r, k) =>
  d3.range(rowCounts[k]).map((j) => ({
    radius: r,
    angle: Math.PI - anglePad - (j * (Math.PI - 2 * anglePad)) / Math.max(1, rowCounts[k] - 1),
  }))
).sort((a, b) => b.angle - a.angle || a.radius - b.radius);

// Each party takes the next block of slots, so it forms one contiguous wedge
const seatParty = rows.flatMap((d) => d3.range(d[SEATS]).map(() => d[PARTY]));
const seatData = slots.map((slot, i) => ({ ...slot, party: seatParty[i] }));

// Majority threshold sits at the boundary between seat (majority-1) and seat majority
// In every row it falls in the gap between that row's last seat before the
// majority seat and its first seat from it on, so the line is stepped.
const gapPoints = radii.map((r) => {
  const before = seatData.filter((s, i) => s.radius === r && i < majority - 1);
  const after = seatData.filter((s, i) => s.radius === r && i >= majority - 1);
  const step = (Math.PI - 2 * anglePad) / Math.max(1, rowCounts[radii.indexOf(r)] - 1);
  // A row with every seat on one side of the threshold puts the line half a step beyond its end
  const lastBefore = before.length ? d3.min(before, (s) => s.angle) : Math.PI - anglePad + step;
  const firstAfter = after.length ? d3.max(after, (s) => s.angle) : anglePad - step;
  return { radius: r, angle: (lastBefore + firstAfter) / 2 };
});
const thetaOuter = gapPoints[gapPoints.length - 1].angle;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const seatX = (r, a) => cx + r * Math.cos(a);
const seatY = (r, a) => cy - r * Math.sin(a);

// Majority threshold line (under the seats) with its label
const lineStops = [
  { radius: rMin - 18, angle: gapPoints[0].angle },
  ...gapPoints,
  { radius: rMax + 26, angle: thetaOuter },
];
svg.append("path")
  .attr("d", d3.line()(lineStops.map((p) => [seatX(p.radius, p.angle), seatY(p.radius, p.angle)])))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("stroke-dasharray", "7,5");
svg.append("text")
  .attr("x", seatX(rMax + 40, thetaOuter)).attr("y", seatY(rMax + 40, thetaOuter))
  .attr("text-anchor", Math.cos(thetaOuter) < 0 ? "end" : "start")
  .attr("fill", t.inkSoft).style("font-size", "16px").style("font-style", "italic")
  .text(`Majority · ${majority} seats`);

// Seats
svg.selectAll("circle.seat").data(seatData).join("circle")
  .attr("class", "seat")
  .attr("cx", (d) => seatX(d.radius, d.angle))
  .attr("cy", (d) => seatY(d.radius, d.angle))
  .attr("r", seatRadius)
  .attr("fill", (d) => color(d.party))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// Legend: swatch + party name + seat count, wrapped into rows and centered
const itemGs = svg.append("g").selectAll("g.item").data(rows).join("g").attr("class", "item");
itemGs.each(function (d) {
  const g = d3.select(this);
  g.append("circle").attr("r", 9).attr("cy", -4).attr("fill", color(d[PARTY]));
  g.append("text").attr("x", 20).attr("y", 2)
    .attr("fill", t.ink).style("font-size", "16px")
    .text(`${d[PARTY]} — ${d[SEATS]}`);
});

const gap = 44;
const itemNodes = itemGs.nodes();
const itemWidths = itemNodes.map((n) => n.getBBox().width);
const legendRows = [];
let current = [];
let currentWidth = 0;
itemWidths.forEach((w, i) => {
  const addW = current.length === 0 ? w : w + gap;
  if (currentWidth + addW > plotW && current.length > 0) {
    legendRows.push(current);
    current = [{ i, w }];
    currentWidth = w;
  } else {
    current.push({ i, w });
    currentWidth += addW;
  }
});
if (current.length) legendRows.push(current);

const legendTop = cy + 60;
legendRows.forEach((row, ri) => {
  let x = cx - (d3.sum(row, (item) => item.w) + gap * (row.length - 1)) / 2;
  row.forEach((item) => {
    d3.select(itemNodes[item.i]).attr("transform", `translate(${x},${legendTop + ri * 36})`);
    x += item.w + gap;
  });
});

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("parliament-basic · javascript · d3 · anyplot.ai");
