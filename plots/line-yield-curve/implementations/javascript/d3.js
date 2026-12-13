// anyplot.ai
// line-yield-curve: Yield Curve (Interest Rate Term Structure)
// Library: d3 7.9.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 90, bottom: 85, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MATURITY = "Maturity";  // role: maturity
const YEARS = "Maturity (years)";  // role: maturity_years
const YIELD = "Yield (%)";  // role: yield_pct
const CURVE = "Curve";  // role: date

// Constants
const BASE_YEARS = 10;  // maturity (years) whose yield anchors the inversion baseline
const NOTE_YEARS = 2;  // maturity (years) where the "Inverted" note sits

// Data: U.S. Treasury yield curves at three key dates, one object per row
const data = [
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 0.05, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 0.32, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 0.52, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 0.79, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 1.15, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 1.43, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 1.63, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 1.78, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 1.87, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 2.17, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 2.22, [CURVE]: "Jan 2022 — Normal" },
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 4.15, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 4.3, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 4.35, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 4.3, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 4.2, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 4.12, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 4.08, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 4.06, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 4.1, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 4.3, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 4.2, [CURVE]: "Jan 2023 — Flat" },
  { [MATURITY]: "1M", [YEARS]: 0.083, [YIELD]: 5.5, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "3M", [YEARS]: 0.25, [YIELD]: 5.47, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "6M", [YEARS]: 0.5, [YIELD]: 5.53, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "1Y", [YEARS]: 1, [YIELD]: 5.44, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "2Y", [YEARS]: 2, [YIELD]: 4.92, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "3Y", [YEARS]: 3, [YIELD]: 4.65, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "5Y", [YEARS]: 5, [YIELD]: 4.37, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "7Y", [YEARS]: 7, [YIELD]: 4.25, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "10Y", [YEARS]: 10, [YIELD]: 3.96, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "20Y", [YEARS]: 20, [YIELD]: 3.87, [CURVE]: "Jul 2023 — Inverted" },
  { [MATURITY]: "30Y", [YEARS]: 30, [YIELD]: 3.82, [CURVE]: "Jul 2023 — Inverted" },
];

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[YEARS] != null && d[YIELD] != null);
const curveNames = Array.from(new Set(valid.map((d) => d[CURVE])));
const curves = curveNames.map((name) => ({
  name,
  rows: valid.filter((d) => d[CURVE] === name).sort((a, b) => a[YEARS] - b[YEARS]),
}));
// The inverted curve is the one whose shortest maturity yields most above its longest
const spread = (c) => c.rows[0][YIELD] - c.rows[c.rows.length - 1][YIELD];
const invCurve = curves.reduce((a, b) => (spread(b) > spread(a) ? b : a));
const RED = t.palette[4];  // semantic: recession signal
let nextSlot = 0;
curves.forEach((c, i) => {
  c.color = c === invCurve ? RED : t.palette[nextSlot++];
  c.dashArray = i === 1 ? "8,5" : null;
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: log x places the clustered short maturities legibly
const [yearsMin, yearsMax] = d3.extent(valid, (d) => d[YEARS]);
const x = d3.scaleLog().domain([yearsMin * 0.84, yearsMax * 1.17]).range([0, iw]);
const yieldExtent = d3.extent(valid, (d) => d[YIELD]);
const y = d3.scaleLinear().domain([yieldExtent[0] - 0.25, yieldExtent[1] + 0.25]).nice().range([ih, 0]);

// Horizontal gridlines only
y.ticks(6).forEach((tick) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(tick)).attr("y2", y(tick))
    .attr("stroke", t.grid)
    .attr("stroke-width", 1);
});

// Inversion zone: between the inverted curve and its 10Y yield, from the first maturity to 10Y
const nearest = (rows, yrs) => d3.least(rows, (a, b) => Math.abs(a[YEARS] - yrs) - Math.abs(b[YEARS] - yrs));
const baseRow = nearest(invCurve.rows, BASE_YEARS);
const baseYield = baseRow[YIELD];
const shadeRows = invCurve.rows.filter((d) => d[YEARS] <= baseRow[YEARS]);

g.append("path")
  .datum(shadeRows)
  .attr("d", d3.area()
    .x((d) => x(d[YEARS]))
    .y0(y(baseYield))
    .y1((d) => y(d[YIELD]))
    .curve(d3.curveCatmullRom.alpha(0.5)))
  .attr("fill", RED)
  .attr("fill-opacity", 0.09)
  .attr("stroke", "none");

g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", y(baseYield)).attr("y2", y(baseYield))
  .attr("stroke", RED)
  .attr("stroke-width", 1)
  .attr("stroke-dasharray", "4,4")
  .attr("opacity", 0.45);

// Label the baseline at its right end
g.append("text").attr("x", iw + 6).attr("y", y(baseYield) - 4)
  .attr("text-anchor", "start").attr("fill", RED)
  .style("font-size", "14px").text(baseRow[MATURITY]);
g.append("text").attr("x", iw + 6).attr("y", y(baseYield) + 12)
  .attr("text-anchor", "start").attr("fill", RED)
  .style("font-size", "14px").text(`${baseYield.toFixed(2)}%`);

const notePt = nearest(invCurve.rows, NOTE_YEARS);
g.append("text")
  .attr("x", x(notePt[YEARS]))
  .attr("y", y(notePt[YIELD]) - 14)
  .attr("text-anchor", "middle")
  .attr("fill", RED)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text("Inverted");

// Curves with haloed markers
const lineGen = d3.line()
  .x((d) => x(d[YEARS]))
  .y((d) => y(d[YIELD]))
  .curve(d3.curveCatmullRom.alpha(0.5));

curves.forEach((curve) => {
  const path = g.append("path")
    .datum(curve.rows)
    .attr("fill", "none")
    .attr("stroke", curve.color)
    .attr("stroke-width", 2.5)
    .attr("d", lineGen);
  if (curve.dashArray) path.attr("stroke-dasharray", curve.dashArray);

  g.append("g").selectAll("circle").data(curve.rows).join("circle")
    .attr("cx", (d) => x(d[YEARS]))
    .attr("cy", (d) => y(d[YIELD]))
    .attr("r", 4)
    .attr("fill", curve.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
});

// X axis: ticks at each maturity in years, labelled with the maturity text
const labelOf = new Map(valid.map((d) => [d[YEARS], d[MATURITY]]));
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(Array.from(labelOf.keys()).sort((a, b) => a - b)).tickFormat((v) => labelOf.get(v) ?? ""));
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll("line").attr("stroke", t.inkSoft);
xAxisG.select(".domain").attr("stroke", t.inkSoft);

// Y axis
const yAxisG = g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat((d) => `${d.toFixed(1)}%`));
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxisG.selectAll("line").attr("stroke", t.inkSoft);
yAxisG.select(".domain").attr("stroke", t.inkSoft);

// Axis titles
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(MATURITY);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2))
  .attr("y", -68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(YIELD);

// Legend: inset card in the upper-right of the plot area
const legPad = 14;
const legLineH = 30;
const legW = 235;
const legH = curves.length * legLineH + legPad * 2;
const legG = g.append("g").attr("transform", `translate(${iw - legW - legPad},${legPad})`);

legG.append("rect")
  .attr("width", legW).attr("height", legH)
  .attr("fill", t.elevatedBg)
  .attr("rx", 4)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

curves.forEach((curve, i) => {
  const cy = legPad + i * legLineH + legLineH / 2;

  const ll = legG.append("line")
    .attr("x1", legPad).attr("y1", cy)
    .attr("x2", legPad + 28).attr("y2", cy)
    .attr("stroke", curve.color)
    .attr("stroke-width", 2.5);
  if (curve.dashArray) ll.attr("stroke-dasharray", curve.dashArray);

  legG.append("circle")
    .attr("cx", legPad + 14).attr("cy", cy)
    .attr("r", 3.5)
    .attr("fill", curve.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);

  legG.append("text")
    .attr("x", legPad + 36)
    .attr("y", cy + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(curve.name);
});

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-yield-curve · javascript · d3 · anyplot.ai");
