// anyplot.ai
// sparkline-basic: Basic Sparkline
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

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
const TICKER = "Ticker";
const DAY = "Trading day";
const PRICE = "Closing price (USD)"; // role: values

// Data: replace this block with your own records, one row per stock and day
const data = [
  { name: "Nova Robotics", ticker: "NVRO", start: 82, drift: 0.55, vol: 2.4, seed: 11 },
  { name: "Bluewave Foods", ticker: "BLUW", start: 54, drift: -0.35, vol: 1.6, seed: 23 },
  { name: "Crestline Energy", ticker: "CRST", start: 130, drift: 0.9, vol: 3.1, seed: 37 },
  { name: "Halcyon Health", ticker: "HLCN", start: 38, drift: -0.5, vol: 1.1, seed: 53 },
].flatMap((sp) => {
  const rng = lcg(sp.seed);
  let price = sp.start;
  return Array.from({ length: 40 }, (_, day) => {
    if (day > 0) price = Math.max(1, price + sp.drift + (rng() - 0.5) * sp.vol * 2);
    return { [STOCK]: sp.name, [TICKER]: sp.ticker, [DAY]: day, [PRICE]: price };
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
    return { name, ticker: sorted[0][TICKER], values: sorted.map((d) => d[PRICE]) };
  });

// Pre-compute per-stock change so the standout mover can be highlighted.
const changes = stocks.map((stock) => {
  const values = stock.values;
  const first = values[0];
  const last = values[values.length - 1];
  return ((last - first) / first) * 100;
});
const standoutIndex = changes.reduce(
  (best, c, i) => (Math.abs(c) > Math.abs(changes[best]) ? i : best),
  0,
);

// Idiomatic D3 data-join: one <g class="row"> per stock, data-bound.
const rows = svg.selectAll("g.row").data(stocks).join("g").attr("class", "row");

rows.each(function (stock, i) {
  const row = d3.select(this);
  const y0 = marginTop + i * rowHeight;
  const values = stock.values;
  const n = values.length;
  const first = values[0];
  const last = values[n - 1];
  const change = changes[i];
  const up = change >= 0;
  const color = up ? t.palette[0] : t.palette[4];
  const arrow = up ? "▲" : "▼";
  const isStandout = i === standoutIndex;

  // Subtle full-row tint calling out the largest absolute mover.
  if (isStandout) {
    row
      .append("rect")
      .attr("x", 0)
      .attr("y", y0)
      .attr("width", sparkX1)
      .attr("height", rowHeight)
      .attr("fill", color)
      .attr("opacity", 0.05);
  }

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

  // Label block — the standout mover gets a bolder company name.
  row
    .append("text")
    .attr("x", labelX)
    .attr("y", y0 + 58)
    .attr("fill", t.ink)
    .style("font-size", "20px")
    .style("font-weight", isStandout ? "700" : "600")
    .text(stock.name);

  row
    .append("text")
    .attr("x", labelX)
    .attr("y", y0 + 82)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .style("letter-spacing", "0.05em")
    .text(stock.ticker);

  const priceLabel = row
    .append("text")
    .attr("x", labelX)
    .attr("y", y0 + 120)
    .attr("fill", t.ink)
    .style("font-size", "22px")
    .style("font-weight", "700");
  priceLabel.append("tspan").text(`$${last.toFixed(2)}`);
  priceLabel
    .append("tspan")
    .attr("dx", "12")
    .attr("fill", color)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(`${arrow} ${Math.abs(change).toFixed(1)}%`);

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
    .attr("stroke", color)
    .attr("stroke-width", 1.5);

  // Last point — filled marker, the current value
  row
    .append("circle")
    .attr("cx", x(n - 1))
    .attr("cy", y(last))
    .attr("r", 5)
    .attr("fill", color)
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
      .attr("fill", color)
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 1.5);
  }
});
