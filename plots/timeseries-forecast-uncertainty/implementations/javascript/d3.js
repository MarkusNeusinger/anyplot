// anyplot.ai
// timeseries-forecast-uncertainty: Time Series Forecast with Uncertainty Band
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 80, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const ACTUAL = "Actual"; // role: actual
const FORECAST = "Forecast"; // role: forecast
const LOWER_80 = "Lower 80%"; // role: lower_80
const UPPER_80 = "Upper 80%"; // role: upper_80
const LOWER_95 = "Lower 95%"; // role: lower_95
const UPPER_95 = "Upper 95%"; // role: upper_95

// Data: monthly cloud-hosting spend, 48 observed months plus a 12-month forecast
// that starts at the last observed month so both lines join seamlessly.
let seed = 20260902;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const historicalMonths = 48;
const totalMonths = 60;
const base = 42000; // USD / month
const data = Array.from({ length: totalMonths }, (_, i) => {
  const central = base + 190 * i + 2800 * Math.sin((2 * Math.PI * i) / 12 - 1.2);
  const row = {
    [DATE]: new Date(Date.UTC(2023, i, 1)).toISOString(),
    [ACTUAL]: null,
    [FORECAST]: null,
    [LOWER_80]: null,
    [UPPER_80]: null,
    [LOWER_95]: null,
    [UPPER_95]: null,
  };
  if (i < historicalMonths) {
    const u1 = Math.max(rand(), 1e-9); // Box-Muller on the seeded generator
    const u2 = rand();
    row[ACTUAL] = Math.round(central + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * 1100);
  }
  if (i >= historicalMonths - 1) {
    const sigma = 750 * Math.sqrt(i - (historicalMonths - 1)); // uncertainty grows with the horizon
    row[FORECAST] = Math.round(central);
    row[LOWER_80] = Math.round(central - 1.2816 * sigma);
    row[UPPER_80] = Math.round(central + 1.2816 * sigma);
    row[LOWER_95] = Math.round(central - 1.96 * sigma);
    row[UPPER_95] = Math.round(central + 1.96 * sigma);
  }
  return row;
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null).map((d) => ({ ...d, date: new Date(d[DATE]) }));
const dates = rows.map((d) => d.date);

// --- Colors ------------------------------------------------------------------
const historicalColor = t.palette[0]; // brand green — observed data
const forecastColor = t.palette[1]; // canonical position 2 — prediction + uncertainty family

// --- SVG mount -----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
const x = d3.scaleUtc().domain(d3.extent(dates)).range([0, iw]);
const values = rows.flatMap((d) => [d[ACTUAL], d[FORECAST], d[LOWER_95], d[UPPER_95]]).filter((v) => v != null);
const y = d3
  .scaleLinear()
  .domain([d3.min(values) * 0.97, d3.max(values) * 1.03])
  .nice()
  .range([ih, 0]);

// --- Gridlines -------------------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Confidence bands (95% wider + lighter underneath, 80% narrower + darker on top) ---
const area95 = d3
  .area()
  .defined((d) => d[LOWER_95] != null)
  .x((d) => x(d.date))
  .y0((d) => y(d[LOWER_95]))
  .y1((d) => y(d[UPPER_95]))
  .curve(d3.curveMonotoneX);

const area80 = d3
  .area()
  .defined((d) => d[LOWER_80] != null)
  .x((d) => x(d.date))
  .y0((d) => y(d[LOWER_80]))
  .y1((d) => y(d[UPPER_80]))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("d", area95).attr("fill", forecastColor).attr("fill-opacity", 0.16).attr("stroke", "none");
g.append("path").datum(rows).attr("d", area80).attr("fill", forecastColor).attr("fill-opacity", 0.32).attr("stroke", "none");

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(6)).tickFormat(d3.utcFormat("%b %Y")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format("$,.0f")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("dy", "1.4em");

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(DATE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -90)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Monthly Hosting Cost (USD)");

// --- Forecast-start marker ---------------------------------------------------
const forecastRows = rows.filter((d) => d[FORECAST] != null).slice(0, 1);
const marker = g.selectAll("g.forecast-start").data(forecastRows).join("g").attr("class", "forecast-start");
marker
  .append("line")
  .attr("x1", (d) => x(d.date))
  .attr("x2", (d) => x(d.date))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,5")
  .attr("opacity", 0.6);
marker
  .append("text")
  .attr("x", (d) => x(d.date) + 10)
  .attr("y", 16)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Forecast start");

// --- Lines: solid historical, dashed forecast (drawn above the bands) --------
const lineActual = d3
  .line()
  .defined((d) => d[ACTUAL] != null)
  .x((d) => x(d.date))
  .y((d) => y(d[ACTUAL]))
  .curve(d3.curveMonotoneX);

const lineForecast = d3
  .line()
  .defined((d) => d[FORECAST] != null)
  .x((d) => x(d.date))
  .y((d) => y(d[FORECAST]))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("d", lineForecast).attr("fill", "none").attr("stroke", forecastColor).attr("stroke-width", 3).attr("stroke-dasharray", "8,5");
g.append("path").datum(rows).attr("d", lineActual).attr("fill", "none").attr("stroke", historicalColor).attr("stroke-width", 3);

// --- Legend (floating card, top-left of the plot area) -----------------------
const legendItems = [
  { label: "Historical", type: "line", color: historicalColor, dash: null },
  { label: FORECAST, type: "line", color: forecastColor, dash: "8,5" },
  { label: "80% confidence", type: "swatch", color: forecastColor, opacity: 0.32 },
  { label: "95% confidence", type: "swatch", color: forecastColor, opacity: 0.16 },
];

const legend = g.append("g").attr("transform", `translate(16, 16)`);
legend
  .append("rect")
  .attr("width", 190)
  .attr("height", legendItems.length * 30 + 14)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("opacity", 0.92);

const legendRows = legend
  .selectAll("g.row")
  .data(legendItems)
  .join("g")
  .attr("class", "row")
  .attr("transform", (_, i) => `translate(16, ${20 + i * 30})`);

legendRows.each(function (d) {
  const row = d3.select(this);
  if (d.type === "line") {
    row
      .append("line")
      .attr("x1", 0)
      .attr("x2", 24)
      .attr("y1", 0)
      .attr("y2", 0)
      .attr("stroke", d.color)
      .attr("stroke-width", 3)
      .attr("stroke-dasharray", d.dash);
  } else {
    row.append("rect").attr("x", 0).attr("y", -8).attr("width", 24).attr("height", 16).attr("rx", 3).attr("fill", d.color).attr("fill-opacity", d.opacity);
  }
  row.append("text").attr("x", 32).attr("y", 5).attr("fill", t.ink).style("font-size", "14px").text(d.label);
});

// --- Title -------------------------------------------------------------------
const title = "Cloud Hosting Costs · timeseries-forecast-uncertainty · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
