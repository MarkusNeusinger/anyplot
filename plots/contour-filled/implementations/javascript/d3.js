// anyplot.ai
// contour-filled: Filled Contour Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

const t = window.ANYPLOT_TOKENS;
const { width: W, height: H } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 190, bottom: 90, left: 100 };
const iw = W - margin.left - margin.right;
const ih = H - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LON = "Longitude offset (°E)"; // role: x
const LAT = "Latitude offset (°N)"; // role: y
const ANOMALY = "Anomaly (hPa)"; // role: z

// Data: sea-level pressure anomaly on a regular 64x40 lon/lat grid, row by row
// (a ridge, a trough and a mild ripple)
const data = d3.cross(d3.range(40), d3.range(64)).map(([j, i]) => {
  const lon = (i / 63) * 16;
  const lat = (j / 39) * 10;
  const ridge = 9 * Math.exp(-(((lon - 4) ** 2) / (2 * 3.2 ** 2) + ((lat - 7.5) ** 2) / (2 * 2.4 ** 2)));
  const trough = -11 * Math.exp(-(((lon - 12) ** 2) / (2 * 3.6 ** 2) + ((lat - 2.8) ** 2) / (2 * 2.6 ** 2)));
  const ripple = 1.5 * Math.sin(lon / 3) * Math.cos(lat / 2.5);
  return { [LON]: lon, [LAT]: lat, [ANOMALY]: ridge + trough + ripple };
});

// Plot: reads only data and the constants above
const lons = [...new Set(data.map((d) => d[LON]))];
const lats = [...new Set(data.map((d) => d[LAT]))];
const gridWidth = lons.length;
const gridHeight = lats.length;
const [lonMin, lonMax] = d3.extent(lons);
const [latMin, latMax] = d3.extent(lats);
const lonAt = (i) => lonMin + (i / (gridWidth - 1)) * (lonMax - lonMin);
const latAt = (j) => latMin + (j / (gridHeight - 1)) * (latMax - latMin);
const values = data.map((d) => d[ANOMALY]);
const maxAbs = d3.max(values, Math.abs);

// --- Scales ------------------------------------------------------------------
const lonScale = d3.scaleLinear().domain([lonMin, lonMax]).range([0, iw]);
const latScale = d3.scaleLinear().domain([latMin, latMax]).range([ih, 0]);
// Diverging Imprint fields ramp centered on the zero anomaly.
const colorScale = d3
  .scaleLinear()
  .domain([-maxAbs, 0, maxAbs])
  .range(t.divFields.map(([, c]) => c))
  .clamp(true);

// Evenly stepped levels; band k fills the region between levels[k-1] and levels[k]
// and takes the color of its midpoint (the outer bands reach to the data extremes).
const levels = d3.ticks(-maxAbs, maxAbs, 14);
const bandColor = (k) => {
  const lo = k === 0 ? -maxAbs : levels[k - 1];
  const hi = k === levels.length ? maxAbs : levels[k];
  return colorScale((lo + hi) / 2);
};
// Cumulative regions (>= each level) painted low to high build the bands; each
// polygon boundary doubles as the contour line of its level.
const bands = d3.contours().size([gridWidth, gridHeight]).thresholds(levels)(values);

const geoTransform = d3.geoTransform({
  point(px, py) {
    // d3.contours places grid sample (i, j) at (i + 0.5, j + 0.5) and pads the
    // border with an outside ring; shift back and clamp to the sampled extent.
    const gx = Math.min(gridWidth - 1, Math.max(0, px - 0.5));
    const gy = Math.min(gridHeight - 1, Math.max(0, py - 0.5));
    this.stream.point(lonScale(lonAt(gx)), latScale(latAt(gy)));
  },
});
const path = d3.geoPath(geoTransform);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", W).attr("height", H);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Clip so band polygons (which extend to the mesh border) never bleed past the plot area.
svg
  .append("clipPath")
  .attr("id", "plot-clip")
  .append("rect")
  .attr("width", iw)
  .attr("height", ih);

const field = g.append("g").attr("clip-path", "url(#plot-clip)");
field.append("rect").attr("width", iw).attr("height", ih).attr("fill", bandColor(0));
field
  .selectAll("path")
  .data(bands)
  .join("path")
  .attr("d", path)
  .attr("fill", (d, k) => bandColor(k + 1))
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.3)
  .attr("stroke-width", 1);

// --- Axes ----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(lonScale).ticks(8).tickFormat((d) => `${d}°`));
const yAxis = g.append("g").call(d3.axisLeft(latScale).ticks(6).tickFormat((d) => `${d}°`));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(LON);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(LAT);

// --- Colorbar legend ------------------------------------------------------------
const barX = iw + 50;
const barWidth = 24;
const barHeight = ih * 0.75;
const barY = (ih - barHeight) / 2;

const legend = g.append("g").attr("transform", `translate(${barX},0)`);
// Stepped colorbar: one swatch per band, the same levels as the plot.
const edges = [-maxAbs, ...levels, maxAbs];
const legendScale = d3.scaleLinear().domain([-maxAbs, maxAbs]).range([barY + barHeight, barY]);
legend
  .selectAll("rect")
  .data(d3.range(edges.length - 1))
  .join("rect")
  .attr("width", barWidth)
  .attr("y", (k) => legendScale(edges[k + 1]))
  .attr("height", (k) => legendScale(edges[k]) - legendScale(edges[k + 1]))
  .attr("fill", (k) => bandColor(k));
legend
  .append("rect")
  .attr("width", barWidth)
  .attr("height", barHeight)
  .attr("y", barY)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft);
const legendAxis = legend
  .append("g")
  .attr("transform", `translate(${barWidth},0)`)
  .call(d3.axisRight(legendScale).tickValues(levels.filter((v, k) => k % 2 === 0)).tickFormat(d3.format(".0f")));
legendAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
legendAxis.selectAll("line").attr("stroke", t.inkSoft);
legendAxis.select(".domain").attr("stroke", t.inkSoft);

legend
  .append("text")
  .attr("x", barWidth / 2)
  .attr("y", barY - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(ANOMALY);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", W / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Pressure Anomaly · contour-filled · javascript · d3 · anyplot.ai");
