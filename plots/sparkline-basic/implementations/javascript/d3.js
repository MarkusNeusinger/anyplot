// anyplot.ai
// sparkline-basic: Basic Sparkline
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// A tiny fixed-seed LCG — the browser has no seeded RNG.
const lcg = (seed) => {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
};

// Columns: set these to your data's column names
const STOCK = "Company";
const DAY = "Trading day";
const PRICE = "Closing price (USD)"; // role: values

// Data: replace this block with your own records, one row per stock and day
const data = [
  { name: "Nova Robotics", start: 82, drift: 0.55, vol: 2.4, seed: 11 },
  { name: "Bluewave Foods", start: 54, drift: -0.35, vol: 1.6, seed: 23 },
  { name: "Crestline Energy", start: 130, drift: 0.9, vol: 3.1, seed: 37 },
  { name: "Halcyon Health", start: 38, drift: -0.5, vol: 1.1, seed: 53 },
].flatMap((sp) => {
  const rng = lcg(sp.seed);
  let price = sp.start;
  return Array.from({ length: 40 }, (_, day) => {
    if (day > 0) price = Math.max(1, price + sp.drift + (rng() - 0.5) * sp.vol * 2);
    return { [STOCK]: sp.name, [DAY]: day, [PRICE]: price };
  });
});

// Plot: reads only data and the constants above
// --- SVG mount ----------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("sparkline-basic · javascript · d3 · anyplot.ai");

// --- Layout: one table-style row per stock, sparkline embedded inline -------
const marginTop = 90;
const rowHeight = 190;
const labelX = 60;
const sparkX0 = 420;
const sparkX1 = width - 60;
const sparkHeight = 140;

const stocks = d3
  .groups(data.filter((d) => d[PRICE] != null), (d) => d[STOCK])
  .map(([name, rowsOf]) => {
    const sorted = rowsOf.slice().sort((p, q) => p[DAY] - q[DAY]);
    return { name, values: sorted.map((d) => d[PRICE]) };
  });

// Idiomatic D3 data-join: one <g class="row"> per stock, data-bound.
const rows = svg.selectAll("g.row").data(stocks).join("g").attr("class", "row");

rows.each(function (stock, i) {
  const row = d3.select(this);
  const y0 = marginTop + i * rowHeight;
  const values = stock.values;
  const n = values.length;
  const first = values[0];
  const last = values[n - 1];
  const color = t.palette[0];
  const markColor = t.palette[1];

  // Divider between rows (table feel — not an axis of the sparkline itself)
  if (i > 0) {
    row
      .append("line")
      .attr("x1", labelX)
      .attr("x2", sparkX1)
      .attr("y1", y0)
      .attr("y2", y0)
      .attr("stroke", t.grid)
      .attr("stroke-width", 1);
  }

  // Label block: series name and its last value
  row
    .append("text")
    .attr("x", labelX)
    .attr("y", y0 + 82)
    .attr("fill", t.ink)
    .style("font-size", "20px")
    .style("font-weight", "600")
    .text(stock.name);

  row
    .append("text")
    .attr("x", labelX)
    .attr("y", y0 + 118)
    .attr("fill", t.ink)
    .style("font-size", "22px")
    .style("font-weight", "700")
    .text(`$${last.toFixed(2)}`);

  // Sparkline — pure line, no axes/ticks/gridlines
  const sparkY0 = y0 + (rowHeight - sparkHeight) / 2;
  const sparkY1 = sparkY0 + sparkHeight;
  const x = d3
    .scaleLinear()
    .domain([0, n - 1])
    .range([sparkX0, sparkX1]);
  const [vMin, vMax] = d3.extent(values);
  const pad = (vMax - vMin) * 0.1 || 1;
  const y = d3
    .scaleLinear()
    .domain([vMin - pad, vMax + pad])
    .range([sparkY1, sparkY0]);

  const area = d3
    .area()
    .x((d, i2) => x(i2))
    .y0(sparkY1)
    .y1((d) => y(d))
    .curve(d3.curveLinear);
  const line = d3
    .line()
    .x((d, i2) => x(i2))
    .y((d) => y(d))
    .curve(d3.curveLinear);

  row
    .append("path")
    .datum(values)
    .attr("d", area)
    .attr("fill", color)
    .attr("opacity", 0.12);
  row
    .append("path")
    .datum(values)
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", color)
    .attr("stroke-width", 2.5)
    .attr("stroke-linejoin", "round")
    .attr("stroke-linecap", "round");

  // First point — subtle hollow reference marker
  row
    .append("circle")
    .attr("cx", x(0))
    .attr("cy", y(first))
    .attr("r", 3.5)
    .attr("fill", t.pageBg)
    .attr("stroke", markColor)
    .attr("stroke-width", 1.5);

  // Last point — filled marker, the current value
  row
    .append("circle")
    .attr("cx", x(n - 1))
    .attr("cy", y(last))
    .attr("r", 5)
    .attr("fill", markColor)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);

  // Min/max markers — small faded dots, skipped where they'd sit on top of
  // the first/last markers already drawn above.
  const maxIdx = values.indexOf(vMax);
  const minIdx = values.indexOf(vMin);
  for (const idx of new Set([minIdx, maxIdx])) {
    if (idx === 0 || idx === n - 1) continue;
    row
      .append("circle")
      .attr("cx", x(idx))
      .attr("cy", y(values[idx]))
      .attr("r", 4)
      .attr("fill", markColor)
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 1.5);
  }
});
