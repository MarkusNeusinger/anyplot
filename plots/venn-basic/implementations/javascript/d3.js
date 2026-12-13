// anyplot.ai
// venn-basic: Venn Diagram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SET_A = "Python"; // role: set_a
const SET_B = "JavaScript"; // role: set_b
const SET_C = "SQL"; // role: set_c
const SIZE = "Respondents"; // role: size

// Data: replace this block with your own records, one object per row.
// Skills reported by 250 surveyed software engineers. Each row flags the sets it
// covers and counts every element in all of them (inclusive sizes).
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 145 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 120 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 95 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 55 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 40 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 35 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 20 },
];

// Plot: reads only data and the constants above
// Set names are the boolean columns (the third is optional); at most three sets fit a readable Venn.
const names = [SET_A, SET_B, SET_C].filter((name) => data.some((d) => d[name] != null));
const n = names.length;
const full = (1 << n) - 1;
const popcount = (m) => names.reduce((c, _, i) => c + ((m >> i) & 1), 0);

// Inclusive size per region mask (bit i set = inside set i)
const inclusive = new Array(full + 1).fill(0);
for (const d of data) {
  const mask = names.reduce((m, name, i) => m | (d[name] ? 1 << i : 0), 0);
  if (mask > 0 && d[SIZE] != null) inclusive[mask] += d[SIZE];
}

// Exclusive count of a region: inclusion-exclusion over the supersets of its mask
const exclusive = (mask) => {
  let sum = 0;
  for (let m = mask; m <= full; m++) {
    if ((m & mask) === mask) sum += (popcount(m) - popcount(mask)) % 2 ? -inclusive[m] : inclusive[m];
  }
  return Math.max(0, sum);
};

const sets = names.map((name, i) => ({ name, size: inclusive[1 << i], color: t.palette[i] }));
const regions = d3.range(1, full + 1).map((mask) => ({ mask, value: exclusive(mask) }));

// Area-proportional radii: r ~ sqrt(size)
const cx = width / 2;
const titleClearance = height * 0.092;
const legendClearance = height * 0.1;
const rMax = Math.min(width, height) * 0.265;
const sizeScale = d3.scaleSqrt().domain([0, d3.max(sets, (d) => d.size)]).range([0, rMax]);
const rad = sets.map((d) => sizeScale(d.size));

const R = rMax * 0.68; // circumradius of the triangle formed by three centers
const cy = n === 3 ? titleClearance + R + rMax : height / 2;
const centroid = { x: cx, y: cy };
let centers;
if (n === 3) {
  centers = [
    { x: cx - R * Math.sin(Math.PI / 3), y: cy + R * Math.cos(Math.PI / 3) }, // bottom-left
    { x: cx + R * Math.sin(Math.PI / 3), y: cy + R * Math.cos(Math.PI / 3) }, // bottom-right
    { x: cx, y: cy - R }, // top
  ];
} else {
  const gap = (rad[0] + (rad[1] || 0)) * 0.75;
  centers = [
    { x: cx - gap / 2, y: cy },
    { x: cx + gap / 2, y: cy },
  ].slice(0, n);
}

function pushFrom(p, from, dist) {
  const dx = p.x - from.x;
  const dy = p.y - from.y;
  const len = Math.hypot(dx, dy) || 1;
  return { x: p.x + (dx / len) * dist, y: p.y + (dy / len) * dist };
}
function midpoint(p, q) {
  return { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 };
}

// Label anchor of a region: inside its circle, away from the others
function labelPos(mask) {
  const members = d3.range(n).filter((i) => (mask >> i) & 1);
  if (members.length === n && n > 1) {
    return n === 2 ? { x: (centers[1].x - rad[1] + centers[0].x + rad[0]) / 2, y: cy } : centroid;
  }
  if (members.length === 1) {
    const i = members[0];
    const from = n === 3 ? centroid : centers[1 - i];
    return pushFrom(centers[i], from, rad[i] * (n === 3 ? 0.55 : 0.5));
  }
  const [i, j] = members;
  const k = 3 - i - j;
  return pushFrom(midpoint(centers[i], centers[j]), centers[k], ((rad[i] + rad[j]) / 2) * 0.32);
}

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Circles, translucent so each overlap reads as a blend
svg
  .selectAll("circle")
  .data(sets)
  .join("circle")
  .attr("cx", (d, i) => centers[i].x)
  .attr("cy", (d, i) => centers[i].y)
  .attr("r", (d, i) => rad[i])
  .attr("fill", (d) => d.color)
  .attr("fill-opacity", 0.6)
  .attr("stroke", (d) => d.color)
  .attr("stroke-width", 3)
  .attr("stroke-opacity", 0.95);

// Exclusive count of each region; the halo keeps it readable over any fill
svg
  .selectAll("text.region")
  .data(regions)
  .join("text")
  .attr("class", "region")
  .attr("x", (d) => labelPos(d.mask).x)
  .attr("y", (d) => labelPos(d.mask).y)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .style("font-size", "28px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("fill", t.ink)
  .text((d) => d.value);

// Legend: set name and total size
const legendY = height - legendClearance * 0.55;
const legendItemWidth = width / sets.length;

const legend = svg
  .selectAll("g.legend-item")
  .data(sets)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${legendItemWidth * i + legendItemWidth / 2}, ${legendY})`);

legend
  .append("rect")
  .attr("x", -11)
  .attr("y", -16)
  .attr("width", 22)
  .attr("height", 22)
  .attr("rx", 3)
  .attr("fill", (d) => d.color)
  .attr("fill-opacity", 0.6)
  .attr("stroke", (d) => d.color)
  .attr("stroke-width", 3);

legend
  .append("text")
  .attr("x", 0)
  .attr("y", 30)
  .attr("text-anchor", "middle")
  .style("font-size", "22px")
  .style("font-weight", "500")
  .attr("fill", t.ink)
  .text((d) => `${d.name} (${d.size})`);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", titleClearance * 0.55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "600")
  .text("venn-basic · javascript · d3 · anyplot.ai");
