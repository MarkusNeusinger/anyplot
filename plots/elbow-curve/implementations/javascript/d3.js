// anyplot.ai
// elbow-curve: Elbow Curve for K-Means Clustering
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 80, bottom: 100, left: 140 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const K_VALUES = "Number of Clusters (k)"; // role: k_values
const INERTIA = "Inertia (Within-Cluster Sum of Squares)"; // role: inertia

// Data: K-means inertia for customer segmentation on annual spend + purchase
// frequency, k = 1..10 (in-memory, deterministic)
const data = [
  { [K_VALUES]: 1, [INERTIA]: 8450 },
  { [K_VALUES]: 2, [INERTIA]: 5120 },
  { [K_VALUES]: 3, [INERTIA]: 3210 },
  { [K_VALUES]: 4, [INERTIA]: 2050 },
  { [K_VALUES]: 5, [INERTIA]: 1780 },
  { [K_VALUES]: 6, [INERTIA]: 1590 },
  { [K_VALUES]: 7, [INERTIA]: 1440 },
  { [K_VALUES]: 8, [INERTIA]: 1330 },
  { [K_VALUES]: 9, [INERTIA]: 1240 },
  { [K_VALUES]: 10, [INERTIA]: 1170 },
];

// Plot
const rows = data.filter((d) => d[K_VALUES] != null && d[INERTIA] != null).sort((a, b) => a[K_VALUES] - b[K_VALUES]);
// The elbow is the point farthest from the chord joining the first and last
// point, both axes scaled to 0..1 (the knee of the curve)
const [kMin, kMax] = d3.extent(rows, (d) => d[K_VALUES]);
const [iMin, iMax] = d3.extent(rows, (d) => d[INERTIA]);
const chordGap = (d) =>
  Math.abs((d[K_VALUES] - kMin) / (kMax - kMin) + (d[INERTIA] - iMin) / (iMax - iMin) - 1);
const elbow = d3.greatest(rows, chordGap);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
const x = d3.scaleLinear().domain([kMin, kMax]).range([0, iw]);
const y = d3.scaleLinear().domain([0, iMax]).nice().range([ih, 0]);

// --- Y-axis gridlines (subtle, no x-axis grid for a single-line chart) --------
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(rows.map((d) => d[K_VALUES])).tickFormat(d3.format("d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(",")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Elbow guide line -----------------------------------------------------
g.append("line")
  .attr("x1", x(elbow[K_VALUES]))
  .attr("x2", x(elbow[K_VALUES]))
  .attr("y1", y(0))
  .attr("y2", y(elbow[INERTIA]))
  .attr("stroke", t.inkSoft)
  .attr("stroke-dasharray", "4,4")
  .attr("stroke-width", 1);

// --- Connecting line (curveMonotoneX: a d3-shape interpolation that keeps the
// curve monotone between points, so the elbow bend reads as a smooth shape
// instead of jointed straight segments, without overshooting the data) -------
const line = d3
  .line()
  .x((d) => x(d[K_VALUES]))
  .y((d) => y(d[INERTIA]))
  .curve(d3.curveMonotoneX);
g.append("path").datum(rows).attr("fill", "none").attr("stroke", t.palette[0]).attr("stroke-width", 3.5).attr("d", line);

// --- Elbow halo: a non-semantic ink ring (no amber) draws the eye to the
// optimal point while its size, not its hue, carries the emphasis ------------
g.append("circle")
  .attr("cx", x(elbow[K_VALUES]))
  .attr("cy", y(elbow[INERTIA]))
  .attr("r", 17)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("opacity", 0.35);

// --- Markers, with the elbow point picked out by size + a bolder page-bg
// stroke rather than a semantic (warning) color ------------------------------
g.selectAll("circle.point")
  .data(rows)
  .join("circle")
  .attr("class", "point")
  .attr("cx", (d) => x(d[K_VALUES]))
  .attr("cy", (d) => y(d[INERTIA]))
  .attr("r", (d) => (d === elbow ? 11 : 7))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (d) => (d === elbow ? 3 : 2));

// --- Elbow annotation (spec explicitly calls for highlighting the optimal k) —
// a small-caps label over a bold value gives the callout its own typographic
// hierarchy instead of a single line at the axis-label weight ----------------
const annotation = g
  .append("g")
  .attr("transform", `translate(${x(elbow[K_VALUES]) + 16},${y(elbow[INERTIA]) - 34})`);
annotation
  .append("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .style("font-weight", "500")
  .style("letter-spacing", "0.06em")
  .text("OPTIMAL CLUSTER COUNT");
annotation
  .append("text")
  .attr("y", 22)
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "700")
  .text(`k = ${elbow[K_VALUES]}`);

// --- Axis labels -------------------------------------------------------------
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(K_VALUES);

svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(INERTIA);

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("elbow-curve · javascript · d3 · anyplot.ai");
