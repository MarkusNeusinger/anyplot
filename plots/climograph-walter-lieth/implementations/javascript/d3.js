// anyplot.ai
// climograph-walter-lieth: Walter-Lieth Climate Diagram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const MONTH = "Month";  // role: month
const TEMP = "Temperature (°C)";  // role: temperature
const PRECIP = "Precipitation (mm)";  // role: precipitation
const STATION = "Station";  // role: station_name
const ELEVATION = "Elevation (m a.s.l.)";  // role: elevation

// Constants
const PERIOD = "1991–2020";
const REGION = "Sicily, Italy";
// Semantic colors: temperature → Imprint red, precipitation → Imprint blue
const TEMP_COLOR = "#AE3030";
const PRCP_COLOR = "#4467A3";

// Data: Palermo, Sicily — Mediterranean climate normals, one object per month
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const TEMPS = [11.1, 11.8, 13.2, 15.7, 19.3, 23.6, 26.7, 27.1, 24.1, 19.8, 15.4, 12.2];
const PRECIPS = [67, 57, 47, 36, 20, 7, 3, 14, 38, 85, 91, 86];
const data = MONTH_NAMES.map((m, i) => ({
  [MONTH]: m,
  [TEMP]: TEMPS[i],
  [PRECIP]: PRECIPS[i],
  [STATION]: "Palermo",
  [ELEVATION]: 15,
}));

// Plot
const margin = { top: 145, right: 115, bottom: 70, left: 82 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const rows = data.filter((d) => d[TEMP] != null && d[PRECIP] != null);
const months = data.map((d) => d[MONTH]);

// Walter-Lieth convention: 10 °C ↔ 20 mm; above 100 mm the scale is compressed to 10:1.
// Precipitation expressed in temperature-axis units:
const PERHUMID_MM = 100;
const pEq = (mm) => (mm <= PERHUMID_MM ? mm / 2 : PERHUMID_MM / 2 + (mm - PERHUMID_MM) / 10);
const mmOf = (v) => (v <= PERHUMID_MM / 2 ? v * 2 : PERHUMID_MM + (v - PERHUMID_MM / 2) * 10);

const tLow = Math.min(0, Math.floor(d3.min(rows, (d) => d[TEMP]) / 10) * 10);
const tHigh = Math.max(
  PERHUMID_MM / 2,
  Math.ceil(Math.max(d3.max(rows, (d) => d[TEMP]), d3.max(rows, (d) => pEq(d[PRECIP]))) / 10) * 10
);
const tempTicks = d3.range(tLow, tHigh + 1, 10);

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const xScale = d3.scaleBand().domain(months).range([0, iw]).padding(0);
const yTemp = d3.scaleLinear().domain([tLow, tHigh]).range([ih, 0]);
const yP = (mm) => yTemp(pEq(mm));
const xMid = (d) => xScale(d[MONTH]) + xScale.bandwidth() / 2;

const tPts = rows.map((d) => [xMid(d), yTemp(d[TEMP])]);
const pPts = rows.map((d) => [xMid(d), yP(d[PRECIP])]);

// Header figures derived from the data
const tempMean = d3.mean(data, (d) => d[TEMP]).toFixed(1);
const precipTotal = Math.round(d3.sum(data, (d) => d[PRECIP]));

// ── Fill patterns + masks ───────────────────────────────────────────────────
const defs = svg.append("defs");

// Arid fill: red dots on translucent red ground
const aPat = defs.append("pattern").attr("id", "aridPat")
  .attr("patternUnits", "userSpaceOnUse").attr("width", 10).attr("height", 10);
aPat.append("rect").attr("width", 10).attr("height", 10).attr("fill", "rgba(174,48,48,0.20)");
aPat.append("circle").attr("cx", 5).attr("cy", 5).attr("r", 1.8)
  .attr("fill", "rgba(174,48,48,0.50)");

// Humid fill: diagonal hatching on translucent blue ground
const hPat = defs.append("pattern").attr("id", "humidPat")
  .attr("patternUnits", "userSpaceOnUse").attr("width", 10).attr("height", 10);
hPat.append("rect").attr("width", 10).attr("height", 10).attr("fill", "rgba(68,103,163,0.20)");
[[-5, 5, 5, -5], [0, 10, 10, 0], [5, 15, 15, 5]].forEach(([x1, y1, x2, y2]) => {
  hPat.append("line").attr("x1", x1).attr("y1", y1).attr("x2", x2).attr("y2", y2)
    .attr("stroke", "rgba(68,103,163,0.55)").attr("stroke-width", 1.5);
});

// Closed polygon below a curve, extended to the full plot width
const belowPath = (pts) => {
  let d = `M0,${ih} L0,${pts[0][1]}`;
  pts.forEach(([x, y]) => { d += ` L${x},${y}`; });
  return d + ` L${iw},${pts[pts.length - 1][1]} L${iw},${ih} Z`;
};

// Mask: shown below primaryPts minus below subtractPts
const addMask = (id, primaryPts, subtractPts) => {
  const m = defs.append("mask").attr("id", id);
  m.append("rect").attr("width", iw).attr("height", ih).attr("fill", "black");
  m.append("path").attr("d", belowPath(primaryPts)).attr("fill", "white");
  if (subtractPts) m.append("path").attr("d", belowPath(subtractPts)).attr("fill", "black");
};

addMask("aridMask", tPts, pPts);
addMask("humidMask", pPts, tPts);
// Perhumid band: below the precipitation curve, above the 100 mm line
addMask("perhumidMask", pPts);
defs.select("#perhumidMask").append("rect").attr("y", yP(PERHUMID_MM))
  .attr("width", iw).attr("height", ih - yP(PERHUMID_MM)).attr("fill", "black");

// ── Grid ────────────────────────────────────────────────────────────────────
g.append("g").selectAll("line").data(tempTicks).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (v) => yTemp(v)).attr("y2", (v) => yTemp(v))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// ── Filled areas ────────────────────────────────────────────────────────────
g.append("rect").attr("width", iw).attr("height", ih)
  .attr("fill", "url(#aridPat)").attr("mask", "url(#aridMask)");
g.append("rect").attr("width", iw).attr("height", ih)
  .attr("fill", "url(#humidPat)").attr("mask", "url(#humidMask)");
g.append("rect").attr("width", iw).attr("height", ih)
  .attr("fill", PRCP_COLOR).attr("mask", "url(#perhumidMask)");

// ── Data lines, extended to the full plot width ─────────────────────────────
const extLinePath = (pts) => {
  const ex = [[0, pts[0][1]], ...pts, [iw, pts[pts.length - 1][1]]];
  return "M" + ex.map(([x, y]) => `${x},${y}`).join(" L");
};

[[tPts, TEMP_COLOR], [pPts, PRCP_COLOR]].forEach(([pts, color]) => {
  g.append("path").attr("d", extLinePath(pts))
    .attr("fill", "none").attr("stroke", color)
    .attr("stroke-width", 2.5).attr("stroke-linejoin", "round");
});

// ── Axes ────────────────────────────────────────────────────────────────────
const axL = g.append("g").call(
  d3.axisLeft(yTemp).tickValues(tempTicks).tickSize(5).tickFormat(d3.format("d"))
);
const axR = g.append("g").attr("transform", `translate(${iw},0)`).call(
  d3.axisRight(yTemp).tickValues(tempTicks).tickSize(5).tickFormat((v) => d3.format("d")(mmOf(v)))
);
const axB = g.append("g").attr("transform", `translate(0,${ih})`).call(
  d3.axisBottom(xScale).tickSize(4)
);
for (const ax of [axL, axR, axB]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("transform", `translate(-60,${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "15px")
  .text(TEMP);
g.append("text")
  .attr("transform", `translate(${iw + 74},${ih / 2}) rotate(90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "15px")
  .text(PRECIP);

// ── Frost months: blocks beneath the month labels (none for a frost-free station) ──
const frost = data.filter((d) => d[TEMP] != null && d[TEMP] < 0);
if (frost.length > 0) {
  g.selectAll("rect.frost").data(frost).join("rect").attr("class", "frost")
    .attr("x", (d) => xScale(d[MONTH])).attr("y", ih + 36)
    .attr("width", xScale.bandwidth()).attr("height", 10).attr("fill", t.palette[5]);
  g.append("text").attr("x", -8).attr("y", ih + 45).attr("text-anchor", "end")
    .attr("fill", t.inkSoft).style("font-size", "14px").text("Frost");
}

// ── Header ──────────────────────────────────────────────────────────────────
svg.append("text").attr("x", width / 2).attr("y", 30)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("climograph-walter-lieth · javascript · d3 · anyplot.ai");

svg.append("text").attr("x", margin.left).attr("y", 72)
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "700")
  .text(data[0][STATION]);

svg.append("text").attr("x", margin.left).attr("y", 100)
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`${REGION}  |  ${data[0][ELEVATION]} m a.s.l.  |  ${PERIOD}`);

const hx = width - margin.right;
svg.append("text").attr("x", hx).attr("y", 72).attr("text-anchor", "end")
  .attr("fill", TEMP_COLOR).style("font-size", "22px").style("font-weight", "700")
  .text(`${tempMean} °C`);
svg.append("text").attr("x", hx).attr("y", 100).attr("text-anchor", "end")
  .attr("fill", PRCP_COLOR).style("font-size", "18px").style("font-weight", "600")
  .text(`${precipTotal} mm/yr`);

svg.append("line")
  .attr("x1", margin.left).attr("x2", width - margin.right)
  .attr("y1", margin.top - 9).attr("y2", margin.top - 9)
  .attr("stroke", t.grid).attr("stroke-width", 1.5);

// ── Plot border ─────────────────────────────────────────────────────────────
g.append("rect").attr("width", iw).attr("height", ih)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1);

// ── Legend ──────────────────────────────────────────────────────────────────
const lx = iw * 0.5 - 100, ly = 18;
const legItems = [
  { patId: "aridPat", lineColor: TEMP_COLOR, label: "Arid  (T > P/2)" },
  { patId: "humidPat", lineColor: PRCP_COLOR, label: "Humid  (P > 2T)" },
];
legItems.forEach(({ patId, lineColor, label }, i) => {
  const y0 = ly + i * 30;
  g.append("rect").attr("x", lx).attr("y", y0).attr("width", 30).attr("height", 16)
    .attr("fill", `url(#${patId})`).attr("stroke", lineColor).attr("stroke-width", 1.5)
    .attr("rx", 2);
  g.append("text").attr("x", lx + 38).attr("y", y0 + 13)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(label);
});
