// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const EAST_WEST = "East–West distance from city center (km)"; // role: x
const NORTH_SOUTH = "North–South distance from city center (km)"; // role: y
const COUNT_LABEL = "Pickups per bin";

// Data: replace this block with your own records, one object per row
// Ride-share pickup requests across a metro area: three clusters plus diffuse demand,
// drawn with a fixed-seed LCG + Box-Muller (the browser has no seeded RNG).
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const randNormal = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const clusters = [
    { cx: -3.2, cy: 2.1, sx: 1.1, sy: 0.9, n: 2200 },
    { cx: 2.6, cy: -1.4, sx: 1.6, sy: 1.3, n: 1600 },
    { cx: -0.5, cy: -3.0, sx: 0.9, sy: 0.7, n: 900 },
  ];
  const rows = [];
  for (const c of clusters) {
    for (let i = 0; i < c.n; i++) {
      rows.push({ [EAST_WEST]: c.cx + randNormal() * c.sx, [NORTH_SOUTH]: c.cy + randNormal() * c.sy });
    }
  }
  for (let i = 0; i < 1300; i++) {
    rows.push({ [EAST_WEST]: (rand() * 2 - 1) * 7, [NORTH_SOUTH]: (rand() * 2 - 1) * 5 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const points = data.filter((d) => d[EAST_WEST] != null && d[NORTH_SOUTH] != null);

const margin = { top: 110, right: 200, bottom: 100, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Scales
const [x0, x1] = d3.extent(points, (d) => d[EAST_WEST]);
const [y0, y1] = d3.extent(points, (d) => d[NORTH_SOUTH]);
const xPad = (x1 - x0) * 0.04;
const yPad = (y1 - y0) * 0.04;
const x = d3.scaleLinear().domain([x0 - xPad, x1 + xPad]).range([0, iw]);
const y = d3.scaleLinear().domain([y0 - yPad, y1 + yPad]).range([ih, 0]);

// Hexagonal binning on a pointy-top axial grid in pixel space: fractional axial
// (q, r) rounded to the nearest hexagon by cube-coordinate rounding.
const gridSize = 26; // hexagons across the plot width, controls bin resolution
const hexRadius = iw / gridSize / Math.sqrt(3);

const cubeRound = (xf, yf, zf) => {
  let rx = Math.round(xf);
  let ry = Math.round(yf);
  let rz = Math.round(zf);
  const dx = Math.abs(rx - xf);
  const dy = Math.abs(ry - yf);
  const dz = Math.abs(rz - zf);
  if (dx > dy && dx > dz) rx = -ry - rz;
  else if (dy > dz) ry = -rx - rz;
  else rz = -rx - ry;
  return [rx, rz];
};
const pixelToHex = (px, py) => {
  const qf = ((Math.sqrt(3) / 3) * px - py / 3) / hexRadius;
  const rf = ((2 / 3) * py) / hexRadius;
  return cubeRound(qf, -qf - rf, rf);
};
const hexCenter = (q, r) => [hexRadius * Math.sqrt(3) * (q + r / 2), hexRadius * 1.5 * r];
const hexPath = (cx, cy, r) => {
  const pts = d3.range(6).map((i) => {
    const angle = (Math.PI / 180) * (60 * i - 30);
    return [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
  });
  return `M${pts.map((p) => p.join(",")).join("L")}Z`;
};

const counts = new Map();
for (const d of points) {
  const [q, r] = pixelToHex(x(d[EAST_WEST]), y(d[NORTH_SOUTH]));
  const key = `${q},${r}`;
  counts.set(key, (counts.get(key) || 0) + 1);
}
const bins = Array.from(counts, ([key, count]) => {
  const [q, r] = key.split(",").map(Number);
  const [cx, cy] = hexCenter(q, r);
  return { cx, cy, count };
});
const maxCount = d3.max(bins, (d) => d.count);

// Imprint sequential (fields) ramp over a square-root count scale: bin counts start
// at 1, so a log would pin the sparsest hexagons to its zero while the sqrt keeps
// the low end spread and the single densest hexagon from swamping the ramp.
const sqrtMax = Math.sqrt(maxCount);
const colorScale = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => 1 + p * (sqrtMax - 1)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const drawRadius = hexRadius * 0.98; // hairline gap between neighboring hexes
g.selectAll(".hex")
  .data(bins)
  .join("path")
  .attr("class", "hex")
  .attr("d", (d) => hexPath(d.cx, d.cy, drawRadius))
  .attr("fill", (d) => colorScale(Math.sqrt(d.count)))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.75);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(EAST_WEST);

svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(NORTH_SOUTH);

// Color bar: vertical gradient on the same sqrt scale, ticked at intermediate counts
const legendX = margin.left + iw + 50;
const legendTop = margin.top;
const legendH = ih * 0.65;
const legendW = 26;
const barScale = d3.scaleSqrt().domain([1, maxCount]).range([legendH, 0]);

const grad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "hexbin-seq")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
d3.range(0, 101, 5).forEach((p) => {
  grad.append("stop").attr("offset", `${p}%`).attr("stop-color", colorScale(1 + (p / 100) * (sqrtMax - 1)));
});

svg.append("rect").attr("x", legendX).attr("y", legendTop).attr("width", legendW).attr("height", legendH).attr("fill", "url(#hexbin-seq)");
const tickValues = [1, ...d3.ticks(0, maxCount, 4).filter((v) => v > 1 && v < maxCount * 0.9), maxCount];
const barAxis = svg
  .append("g")
  .attr("transform", `translate(${legendX + legendW},${legendTop})`)
  .call(d3.axisRight(barScale).tickValues(tickValues).tickFormat(d3.format(",d")).tickSize(6));
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.select(".domain").remove();
svg
  .append("text")
  .attr("transform", `translate(${legendX - 14}, ${legendTop + legendH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(COUNT_LABEL);

// Title & subtitle
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "32px")
  .style("font-weight", "600")
  .text("hexbin-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 82)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`${points.length.toLocaleString()} ride-share pickup requests, binned into ${bins.length} hexagons`);
