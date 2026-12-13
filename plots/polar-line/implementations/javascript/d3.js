// anyplot.ai
// polar-line: Polar Line Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: theta
const RADIUS = ["Summer", "Winter"]; // role: radius

// Data: replace this block with your own records, one object per row
// Average wind speed by compass direction at a coastal weather station,
// summer vs. winter: prevailing westerlies, stronger in winter.
const compass = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const summerSpeed = [12, 10, 9, 8, 7, 6, 7, 9, 12, 15, 18, 22, 25, 23, 19, 15];
const winterSpeed = [18, 16, 14, 12, 10, 9, 10, 13, 17, 22, 27, 32, 36, 33, 28, 22];
const data = compass.map((c, i) => ({
  [DIRECTION]: c,
  [RADIUS[0]]: summerSpeed[i],
  [RADIUS[1]]: winterSpeed[i],
}));

// Plot: reads only data and the constants above
const directions = data.map((d) => d[DIRECTION]);
// The second series takes palette[2] (blue) instead of palette[1]: a warm/cold
// semantic pairing with the brand-green first series.
const seriesColor = (i) => (i === 0 ? t.palette[0] : t.palette[(i + 1) % t.palette.length]);
const series = RADIUS.map((name, i) => ({
  name,
  id: i,
  color: seriesColor(i),
  points: data.map((d, k) => ({ k, v: d[name] })).filter((p) => p.v != null),
}));
const maxSpeed = d3.max(data, (d) => d3.max(RADIUS, (name) => d[name]));

// --- Layout -------------------------------------------------------------------
const centerX = width / 2;
const labelOffset = 34;
// Room reserved for the title above and the legend below; the rings fill the rest
const topRoom = 95;
const bottomRoom = 85;
const outerRadius = Math.min((width / 2 - 70), (height - topRoom - bottomRoom) / 2 - labelOffset - 10);
const centerY = topRoom + (height - topRoom - bottomRoom) / 2;

const angle = d3.scaleLinear().domain([0, directions.length]).range([0, 2 * Math.PI]);
const radius = d3.scaleLinear().domain([0, maxSpeed]).nice().range([0, outerRadius]);
const radiusTicks = radius.ticks(4).filter((v) => v > 0);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${centerX},${centerY})`);

// --- Grid: concentric circles + radial spokes ------------------------------
const gridGroup = g.append("g");
gridGroup
  .selectAll("circle")
  .data(radiusTicks)
  .join("circle")
  .attr("r", (d) => radius(d))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

gridGroup
  .selectAll("line")
  .data(d3.range(directions.length))
  .join("line")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", (i) => outerRadius * Math.sin(angle(i)))
  .attr("y2", (i) => -outerRadius * Math.cos(angle(i)))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Radial tick labels (placed along a spoke clear of the data lines) ------
const tickAngle = angle(5.5); // between ESE and SE, where both curves run closest to the center
g.selectAll(".radius-tick")
  .data(radiusTicks)
  .join("text")
  .attr("class", "radius-tick")
  .attr("x", (d) => radius(d) * Math.sin(tickAngle) + 6)
  .attr("y", (d) => -radius(d) * Math.cos(tickAngle))
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("paint-order", "stroke")
  .style("font-size", "14px")
  .text((d) => `${d} km/h`);

// --- Direction labels ---------------------------------------------------------
g.selectAll(".direction-label")
  .data(d3.range(directions.length))
  .join("text")
  .attr("class", "direction-label")
  .attr("x", (i) => (outerRadius + labelOffset) * Math.sin(angle(i)))
  .attr("y", (i) => -(outerRadius + labelOffset) * Math.cos(angle(i)))
  .attr("text-anchor", (i) => {
    const s = Math.sin(angle(i));
    if (s > 0.15) return "start";
    if (s < -0.15) return "end";
    return "middle";
  })
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((i) => directions[i]);

// --- Radial fill between the first two series — spotlights the gap ----------
if (RADIUS.length > 1) {
  const [lowName, highName] = RADIUS;
  const bothRows = data.map((d, k) => ({ k, lo: d[lowName], hi: d[highName] })).filter((r) => r.lo != null && r.hi != null);
  const seasonGap = d3
    .areaRadial()
    .angle((r) => angle(r.k))
    .innerRadius((r) => radius(Math.min(r.lo, r.hi)))
    .outerRadius((r) => radius(Math.max(r.lo, r.hi)))
    .curve(d3.curveLinearClosed);

  g.append("path")
    .datum(bothRows)
    .attr("d", seasonGap)
    .attr("fill", series[1].color)
    .attr("fill-opacity", 0.12)
    .attr("stroke", "none");
}

// --- Lines (closed loop — cyclical data) + markers ---------------------------
const lineRadial = d3
  .lineRadial()
  .angle((p) => angle(p.k))
  .radius((p) => radius(p.v))
  .curve(d3.curveLinearClosed);

for (const s of series) {
  g.append("path")
    .datum(s.points)
    .attr("d", lineRadial)
    .attr("fill", "none")
    .attr("stroke", s.color)
    .attr("stroke-width", 3)
    .attr("stroke-linejoin", "round");

  g.selectAll(`.marker-${s.id}`)
    .data(s.points)
    .join("circle")
    .attr("class", `marker-${s.name}`)
    .attr("cx", (p) => radius(p.v) * Math.sin(angle(p.k)))
    .attr("cy", (p) => -radius(p.v) * Math.cos(angle(p.k)))
    .attr("r", 5)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
}

// --- Legend -------------------------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${centerX - 110},${height - 46})`);
series.forEach((s, i) => {
  const item = legend.append("g").attr("transform", `translate(${i * 130},0)`);
  item
    .append("line")
    .attr("x1", 0)
    .attr("x2", 24)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", s.color)
    .attr("stroke-width", 3);
  item
    .append("circle")
    .attr("cx", 12)
    .attr("cy", 0)
    .attr("r", 5)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  item
    .append("text")
    .attr("x", 32)
    .attr("y", 0)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(s.name);
});

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "600")
  .text("polar-line · javascript · d3 · anyplot.ai");
