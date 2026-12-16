// anyplot.ai
// timeseries-decomposition: Time Series Decomposition Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const PERIOD = 12; // seasonal cycle length in observations (monthly data)

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const SALES = "Sales ($)"; // role: value

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
function approxNormal(rand) {
  // Irwin-Hall sum-of-12-uniforms approximation of a standard normal draw
  let sum = 0;
  for (let i = 0; i < 12; i += 1) sum += rand();
  return sum - 6;
}
const rand = lcg(7);
// Holiday-shopping seasonal shape: soft summer dip, sharp Nov/Dec spike
const SEASONAL_SHAPE = [
  -3200, -2600, -800, 400, 1200, 1800, 900, -400, -1600, -600, 4200, 8600,
];
const data = Array.from({ length: 120 }, (_, i) => {
  const month = new Date(Date.UTC(2015, i, 1));
  const trendComponent = 42000 + 9500 * Math.log1p(i); // decelerating growth
  const noiseComponent = 900 * approxNormal(rand);
  return {
    [DATE]: month.toISOString().slice(0, 10),
    [SALES]:
      trendComponent + SEASONAL_SHAPE[month.getUTCMonth()] + noiseComponent,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const dates = rows.map((d) => new Date(d[DATE]));
const sales = rows.map((d) => d[SALES]);

// Additive decomposition: centered moving average, then seasonal averaging
function centeredMovingAverage(values, period) {
  const half = Math.floor(period / 2);
  return values.map((_, i) => {
    if (i < half || i >= values.length - half) return null;
    const window = values.slice(i - half, i + half + 1);
    if (window.some((v) => v == null)) return null;
    // An even period weights the two end points by one half
    const weights = window.map((_, k) =>
      period % 2 === 0 && (k === 0 || k === window.length - 1) ? 0.5 : 1,
    );
    return d3.sum(window, (v, k) => v * weights[k]) / period;
  });
}

const trend = centeredMovingAverage(sales, PERIOD);
const detrended = sales.map((v, i) =>
  v == null || trend[i] == null ? null : v - trend[i],
);
// A position with no estimate (series shorter than the window) counts as 0
const seasonalByPosition = d3.range(PERIOD).map(
  (p) => d3.mean(detrended.filter((v, i) => v != null && i % PERIOD === p)) ?? 0,
);
const seasonalMean = d3.mean(seasonalByPosition);
const seasonal = sales.map((_, i) => seasonalByPosition[i % PERIOD] - seasonalMean);
const residual = sales.map((v, i) =>
  v == null || trend[i] == null ? null : v - trend[i] - seasonal[i],
);

// Layout
const margin = { top: 100, right: 60, bottom: 70, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const panelGap = 28;

const panels = [
  { label: "Original", color: t.palette[0], values: sales, signed: false },
  { label: "Trend", color: t.palette[1], values: trend, signed: false },
  { label: "Seasonal", color: t.palette[2], values: seasonal, signed: true },
  { label: "Residual", color: t.inkSoft, values: residual, signed: true },
];
const panelHeight = (ih - panelGap * (panels.length - 1)) / panels.length;

const x = d3.scaleUtc().domain(d3.extent(dates)).range([0, iw]);
const xTicks = x.ticks(d3.utcYear.every(1));

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "27px")
  .style("font-weight", "700")
  .text("timeseries-decomposition · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 78)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(
    "Monthly retail sales, decomposed into trend, seasonal, and residual components",
  );

// Panels
const panelGroups = svg
  .selectAll(".panel")
  .data(panels)
  .join("g")
  .attr("class", "panel")
  .attr(
    "transform",
    (panel, i) =>
      `translate(${margin.left},${margin.top + i * (panelHeight + panelGap)})`,
  );

panelGroups.each(function (panel, i) {
  const isLast = i === panels.length - 1;
  const g = d3.select(this);

  const points = dates.map((d, j) => ({ date: d, value: panel.values[j] }));
  const defined = points.filter((p) => p.value != null);
  // A component with no estimates (very short series) falls back to 0..1
  let [lo, hi] = d3.extent(defined, (p) => p.value);
  lo ??= 0;
  hi ??= 1;
  if (panel.signed) {
    const span = Math.max(Math.abs(lo), Math.abs(hi));
    lo = -span;
    hi = span;
  }
  const y = d3.scaleLinear().domain([lo, hi]).nice().range([panelHeight, 0]);

  // Vertical gridlines shared across panels: trace one date through all four
  g.selectAll(".gridline")
    .data(xTicks)
    .join("line")
    .attr("x1", (d) => x(d))
    .attr("x2", (d) => x(d))
    .attr("y1", 0)
    .attr("y2", panelHeight)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1);

  // Zero reference line for signed components
  if (panel.signed) {
    g.append("line")
      .attr("x1", 0)
      .attr("x2", iw)
      .attr("y1", y(0))
      .attr("y2", y(0))
      .attr("stroke", t.inkSoft)
      .attr("stroke-width", 1)
      .attr("stroke-dasharray", "4,4")
      .attr("opacity", 0.6);
  }

  if (panel.label === "Residual") {
    g.selectAll(".resid-stem")
      .data(defined)
      .join("line")
      .attr("x1", (d) => x(d.date))
      .attr("x2", (d) => x(d.date))
      .attr("y1", y(0))
      .attr("y2", (d) => y(d.value))
      .attr("stroke", panel.color)
      .attr("stroke-width", 1.5)
      .attr("opacity", 0.55);
    g.selectAll(".resid-dot")
      .data(defined)
      .join("circle")
      .attr("cx", (d) => x(d.date))
      .attr("cy", (d) => y(d.value))
      .attr("r", 3.2)
      .attr("fill", panel.color);
  } else {
    const line = d3
      .line()
      .defined((d) => d.value != null)
      .x((d) => x(d.date))
      .y((d) => y(d.value))
      .curve(d3.curveMonotoneX);
    g.append("path")
      .datum(points)
      .attr("fill", "none")
      .attr("stroke", panel.color)
      .attr("stroke-width", i === 0 ? 3 : 2.5)
      .attr("d", line);
  }

  // Y axis
  const yAxis = g.append("g").call(d3.axisLeft(y).ticks(4).tickSize(4));
  yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
  yAxis.selectAll("line").attr("stroke", t.inkSoft);
  yAxis.select(".domain").attr("stroke", t.inkSoft);

  // X axis: tick labels only on the bottom panel, keep the domain line on all
  const xAxisG = g
    .append("g")
    .attr("transform", `translate(0,${panelHeight})`)
    .call(
      d3
        .axisBottom(x)
        .tickValues(xTicks)
        .tickFormat(isLast ? d3.utcFormat("%Y") : () => "")
        .tickSize(isLast ? 4 : 0),
    );
  xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  xAxisG.selectAll("line").attr("stroke", t.inkSoft);
  xAxisG.select(".domain").attr("stroke", t.inkSoft);

  // Panel label
  g.append("text")
    .attr("x", 0)
    .attr("y", -8)
    .attr("fill", t.ink)
    .style("font-size", "17px")
    .style("font-weight", "600")
    .text(panel.label);
});

// Shared x-axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(DATE);

// Shared y-axis unit label
svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(SALES);
