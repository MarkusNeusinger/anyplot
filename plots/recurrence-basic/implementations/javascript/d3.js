// anyplot.ai
// recurrence-basic: Recurrence Plot for Nonlinear Time Series
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-11-30

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 60, bottom: 100, left: 100 };
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const iw = side;  // square plot area
const ih = side;

// Constants
const TAU = 3;  // delay of the time-delay embedding, in samples
const RECURRENCE_RATE = 0.15;  // share of state pairs closer than the threshold

// Columns: set these to your data's column names
const TIME = "Time Index";  // role: time
const VALUE = "State";  // role: value
const THRESHOLD = "Threshold";  // role: threshold

// Data: logistic map (deterministic, r=3.85 → chaotic regime); replace with one record per time step
const data = d3.range(350)
  .reduce((xs, k) => [...xs, k ? 3.85 * xs[k - 1] * (1 - xs[k - 1]) : 0.5], [])
  .slice(50)  // drop the 50 burn-in steps
  .map((x, k) => ({ [TIME]: k, [VALUE]: x }));

// Plot: reads only data and the constants above
const series = data.map((d) => d[VALUE]);
const M = series.length - TAU;        // embedded points

// Time-delay embedding: e[i] = [x(i), x(i + TAU)]
const emb = d3.range(M).map((i) => [series[i], series[i + TAU]]);

// Euclidean distance matrix — collect upper triangle for threshold
const dist = Array.from({ length: M }, () => new Float32Array(M));
const upperD = [];
for (let i = 0; i < M; i++) {
  for (let j = i + 1; j < M; j++) {
    const d = Math.hypot(emb[i][0] - emb[j][0], emb[i][1] - emb[j][1]);
    dist[i][j] = dist[j][i] = d;
    upperD.push(d);
  }
}
upperD.sort((a, b) => a - b);
const eps = upperD[Math.floor(upperD.length * RECURRENCE_RATE)];  // distance threshold (THRESHOLD role)

// Recurrent pairs (i, j): one record per cell closer than the threshold
const cells = [];
for (let i = 0; i < M; i++) {
  for (let j = 0; j < M; j++) if (dist[i][j] <= eps) cells.push({ i, j });
}

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

svg.append("rect").attr("width", width).attr("height", height).attr("fill", t.pageBg);

const g = svg.append("g").attr("transform", `translate(${margin.left + (width - margin.left - margin.right - side) / 2},${margin.top})`);

// Scales: one unit per time index, so each cell spans exactly one band
const xScale = d3.scaleLinear().domain([0, M]).range([0, iw]);
const yScale = d3.scaleLinear().domain([0, M]).range([0, ih]);

// Recurrence cells: one rect per recurrent pair
g.append("g").attr("shape-rendering", "crispEdges")
  .selectAll("rect").data(cells).join("rect")
  .attr("x", d => xScale(d.i)).attr("y", d => yScale(d.j))
  .attr("width", iw / M).attr("height", ih / M)
  .attr("fill", t.palette[0]);  // Imprint palette position 1

// Plot border — slightly heavier for visual definition
g.append("rect")
  .attr("x", 0).attr("y", 0)
  .attr("width", iw).attr("height", ih)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft).attr("stroke-width", 1);

// --- Axes ------------------------------------------------------------------
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(6).tickSize(4));
const yAxisG = g.append("g")
  .call(d3.axisLeft(yScale).ticks(6).tickSize(4));

for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", "none");  // border rect handles the edge
}

// --- Axis labels -----------------------------------------------------------
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px")
  .text(`${TIME} (i)`);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2)).attr("y", -62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px")
  .text(`${TIME} (j)`);

// --- Title -----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("recurrence-basic · javascript · d3 · anyplot.ai");
