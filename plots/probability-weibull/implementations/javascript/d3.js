// anyplot.ai
// probability-weibull: Weibull Probability Plot for Reliability Analysis
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 100, bottom: 120, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const MAJOR_PROBS = [0.01, 0.1, 0.5, 0.9, 0.99]; // heavier grid rows (Weibull paper)
const MINOR_PROBS = [0.05, 0.2]; // lighter grid rows
const CHAR_LIFE_PROB = 0.632; // characteristic life: 1 - 1/e
const TICK_PROBS = [0.01, 0.05, 0.1, 0.2, 0.5, CHAR_LIFE_PROB, 0.9, 0.99]; // probability axis ticks

// Columns: set these to your data's column names
const TIME = "Time to Failure (hours)"; // role: time_to_failure
const CENSORED = "Right-censored"; // role: is_censored

// Data: replace this block with your own records, one row per unit.
// Turbine blade fatigue life: 20 units, 3 of them suspended (right-censored) among the failures,
// a seeded random sample from Weibull(shape 2.2, scale 3,600 h)
const data = [
  { [TIME]: 620, [CENSORED]: false },
  { [TIME]: 1140, [CENSORED]: false },
  { [TIME]: 1510, [CENSORED]: false },
  { [TIME]: 1520, [CENSORED]: false },
  { [TIME]: 1560, [CENSORED]: true },
  { [TIME]: 2300, [CENSORED]: false },
  { [TIME]: 2510, [CENSORED]: false },
  { [TIME]: 3000, [CENSORED]: false },
  { [TIME]: 3410, [CENSORED]: false },
  { [TIME]: 3770, [CENSORED]: true },
  { [TIME]: 3880, [CENSORED]: false },
  { [TIME]: 4010, [CENSORED]: false },
  { [TIME]: 4250, [CENSORED]: false },
  { [TIME]: 4350, [CENSORED]: false },
  { [TIME]: 4450, [CENSORED]: true },
  { [TIME]: 4880, [CENSORED]: false },
  { [TIME]: 4920, [CENSORED]: false },
  { [TIME]: 5170, [CENSORED]: false },
  { [TIME]: 5670, [CENSORED]: false },
  { [TIME]: 7110, [CENSORED]: false },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TIME] != null).sort((a, b) => a[TIME] - b[TIME]);
const n = rows.length;
const weibullY = (F) => Math.log(-Math.log(1 - F));

// Johnson's adjusted rank (suspensions counted), then Bernard's median rank (rank - 0.3) / (n + 0.4)
let prevRank = 0;
const plotData = rows.map((d, i) => {
  if (!d[CENSORED]) {
    prevRank += (n + 1 - prevRank) / (1 + n - i);
    const F = (prevRank - 0.3) / (n + 0.4);
    return { time: d[TIME], failed: true, F, yw: weibullY(F) };
  }
  return { time: d[TIME], failed: false, F: null, yw: null };
});

const failures = plotData.filter((d) => d.failed);
const censored = plotData.filter((d) => !d.failed);

// OLS regression in Weibull coordinates: yw = β·ln(t) + b
const lnT = (d) => Math.log(d.time);
const nF  = failures.length;
const sx  = d3.sum(failures, lnT);
const sy  = d3.sum(failures, (d) => d.yw);
const sxy = d3.sum(failures, (d) => lnT(d) * d.yw);
const sxx = d3.sum(failures, (d) => lnT(d) * lnT(d));
const beta       = (nF * sxy - sx * sy) / (nF * sxx - sx * sx);
const bIntercept = (sy - beta * sx) / nF;
const eta        = Math.round(Math.exp(-bIntercept / beta));

// Axis extents come from the data: time padded on both sides, probabilities from the tick rows
const tMin = d3.min(rows, (d) => d[TIME]) * 0.53;
const tMax = d3.max(rows, (d) => d[TIME]) * 1.55;
const yMin = weibullY(d3.min(TICK_PROBS));
const yMax = weibullY(d3.max(TICK_PROBS));

// Time ticks double from the first 5·10^k inside the domain
const timeTicks = [];
for (let v = 5 * 10 ** Math.ceil(Math.log10(tMin / 5)); v <= tMax; v *= 2) timeTicks.push(v);
const etaInRange = eta >= tMin && eta <= tMax;

// SVG + defs (clip path + subtle drop-shadow filter for info boxes)
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "plot-clip")
  .append("rect").attr("width", iw).attr("height", ih);
const shadowFilter = defs.append("filter")
  .attr("id", "box-shadow").attr("x", "-20%").attr("y", "-20%").attr("width", "140%").attr("height", "140%");
shadowFilter.append("feDropShadow")
  .attr("dx", 0).attr("dy", 1.5).attr("stdDeviation", 2.5).attr("flood-color", "rgba(0,0,0,0.10)");

const g     = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const plotG = g.append("g").attr("clip-path", "url(#plot-clip)");

// Scales
const x = d3.scaleLog().domain([tMin, tMax]).range([0, iw]);
const y = d3.scaleLinear().domain([yMin, yMax]).range([ih, 0]);

// Horizontal grid — major rows heavier (1.0px), minor rows lighter (0.5px) to mimic Weibull paper
MAJOR_PROBS.forEach((F) => {
  plotG.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(weibullY(F))).attr("y2", y(weibullY(F)))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});
MINOR_PROBS.forEach((F) => {
  plotG.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(weibullY(F))).attr("y2", y(weibullY(F)))
    .attr("stroke", t.grid).attr("stroke-width", 0.5);
});
// Vertical grid at the time ticks
timeTicks.forEach((v) => {
  plotG.append("line")
    .attr("x1", x(v)).attr("x2", x(v)).attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// 63.2% characteristic life reference line (amber dashed)
const y632 = y(weibullY(CHAR_LIFE_PROB));
plotG.append("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", y632).attr("y2", y632)
  .attr("stroke", t.amber).attr("stroke-width", 2).attr("stroke-dasharray", "8 4");

if (etaInRange) {
  plotG.append("line")
    .attr("x1", x(eta)).attr("x2", x(eta)).attr("y1", y632).attr("y2", ih)
    .attr("stroke", t.amber).attr("stroke-width", 1.5).attr("stroke-dasharray", "5 3");
}

// Fitted Weibull line using d3.line() generator
const lineGen = d3.line().x((d) => x(d.tx)).y((d) => y(d.yw));
const fitData = [tMin, tMax].map((tx) => ({ tx, yw: beta * Math.log(tx) + bIntercept }));
plotG.append("path")
  .datum(fitData).attr("d", lineGen)
  .attr("stroke", t.palette[2]).attr("stroke-width", 2.5).attr("fill", "none");

// Failure points — filled green circles
plotG.selectAll(".fail")
  .data(failures).join("circle").attr("class", "fail")
  .attr("cx", (d) => x(d.time)).attr("cy", (d) => y(d.yw))
  .attr("r", 7)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 1.5)
  .append("title").text((d) => `Failure at ${d3.format(",")(d.time)} h: F = ${(d.F * 100).toFixed(1)}%`);

// Y-axis: idiomatic d3.axisLeft with Weibull probability tick formatting
const yAxis = d3.axisLeft(y)
  .tickValues(TICK_PROBS.map(weibullY))
  .tickFormat((yw) => {
    const F = 1 - Math.exp(-Math.exp(yw));
    if (Math.abs(F - CHAR_LIFE_PROB) < 0.002) return "63.2%";
    return `${Math.round(F * 100)}%`;
  })
  .tickSize(6);
const yAxisG = g.append("g").call(yAxis);
yAxisG.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px").attr("x", -10);
yAxisG.selectAll(".tick line").attr("stroke", t.inkSoft);
yAxisG.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);

// X-axis: idiomatic d3.axisBottom with doubling log tick values
const xAxis = d3.axisBottom(x)
  .tickValues(timeTicks)
  .tickFormat((v) => v >= 1000 ? `${v / 1000}k` : `${v}`)
  .tickSize(6);
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(xAxis);
xAxisG.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll(".tick line").attr("stroke", t.inkSoft);
xAxisG.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);

// Censored suspensions: hollow + crosshair markers below x-axis, clear of the tick labels
censored.forEach((d) => {
  const cx = x(d.time);
  const cy = ih + 50;
  g.append("circle").attr("cx", cx).attr("cy", cy).attr("r", 7)
    .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 2)
    .attr("pointer-events", "all")
    .append("title").text(`Suspended at ${d3.format(",")(d.time)} h`);
  g.append("line").attr("x1", cx - 4).attr("x2", cx + 4).attr("y1", cy).attr("y2", cy)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
  g.append("line").attr("x1", cx).attr("x2", cx).attr("y1", cy - 4).attr("y2", cy + 4)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
});

// Annotations in ink beside the amber lines (amber text is too faint on the light page)
g.append("text").attr("x", iw - 8).attr("y", y632 - 10)
  .attr("text-anchor", "end").attr("fill", t.ink)
  .style("font-size", "15px").style("font-weight", "500")
  .text("63.2% — Characteristic Life");

if (etaInRange) {
  g.append("text").attr("x", x(eta) + 8).attr("y", ih - 20)
    .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "500")
    .text(`η = ${eta.toLocaleString("en-US")} h`);
}

// Parameter box — generous padding, amber accent border, drop shadow
const pX = 16, pY = 16;
g.append("rect").attr("x", pX).attr("y", pY).attr("width", 204).attr("height", 84)
  .attr("fill", t.elevatedBg).attr("rx", 5)
  .attr("stroke", t.amber).attr("stroke-width", 1.5).attr("stroke-opacity", 0.55)
  .attr("filter", "url(#box-shadow)");
g.append("text").attr("x", pX + 16).attr("y", pY + 30)
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600")
  .text(`β = ${beta.toFixed(2)}  (shape)`);
g.append("text").attr("x", pX + 16).attr("y", pY + 60)
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600")
  .text(`η = ${eta.toLocaleString("en-US")} h  (scale)`);

// Legend — generous padding, neutral border, drop shadow
const lx = iw - 172, ly = ih - 130; // lower right, below the fit line
g.append("rect").attr("x", lx).attr("y", ly).attr("width", 169).attr("height", 114)
  .attr("fill", t.elevatedBg).attr("rx", 5)
  .attr("stroke", t.grid).attr("stroke-width", 1.5)
  .attr("filter", "url(#box-shadow)");
// Failure row
g.append("circle").attr("cx", lx + 18).attr("cy", ly + 25).attr("r", 6)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 1.5);
g.append("text").attr("x", lx + 34).attr("y", ly + 25)
  .attr("dominant-baseline", "middle").attr("fill", t.ink).style("font-size", "14px").text("Failure");
// Suspended row
g.append("circle").attr("cx", lx + 18).attr("cy", ly + 57).attr("r", 6)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 2);
g.append("line").attr("x1", lx + 14).attr("x2", lx + 22).attr("y1", ly + 57).attr("y2", ly + 57)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
g.append("line").attr("x1", lx + 18).attr("x2", lx + 18).attr("y1", ly + 53).attr("y2", ly + 61)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
g.append("text").attr("x", lx + 34).attr("y", ly + 57)
  .attr("dominant-baseline", "middle").attr("fill", t.ink).style("font-size", "14px").text("Suspended");
// Weibull fit row
g.append("line").attr("x1", lx + 10).attr("x2", lx + 26).attr("y1", ly + 89).attr("y2", ly + 89)
  .attr("stroke", t.palette[2]).attr("stroke-width", 2.5);
g.append("text").attr("x", lx + 34).attr("y", ly + 89)
  .attr("dominant-baseline", "middle").attr("fill", t.ink).style("font-size", "14px").text("Weibull fit");

// Axis labels
g.append("text").attr("x", iw / 2).attr("y", ih + 80)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text(TIME);
svg.append("text")
  .attr("transform", `translate(32,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text("Cumulative Failure Probability F(t)");

// Title
svg.append("text").attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("probability-weibull · javascript · d3 · anyplot.ai");
