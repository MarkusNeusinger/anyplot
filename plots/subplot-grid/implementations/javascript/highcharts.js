// anyplot.ai
// subplot-grid: Subplot Grid Layout
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Fixed-seed LCG (no seeded RNG in the browser)
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}
const rand = lcg(20260909);
function randNormal(mean, sd) {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const MONTH = "Month"; // role: x
const VISITS = "Visits (thousands)"; // role: y
const SIGNUPS = "New signups"; // more columns of the same x/y roles
const CATEGORY = "Product category"; // more columns of the same x/y roles
const REVENUE = "Revenue (thousand $)"; // more columns of the same x/y roles
const PRICE = "Price ($)"; // more columns of the same x/y roles
const RATING = "Rating (1-5)"; // more columns of the same x/y roles
const ORDER_VALUE = "Order value ($)"; // more columns of the same x/y roles

// Data: one wide table; every panel fills its own columns on its first rows, the rest stay null
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const seasonal = [1, 0, -1, -2, -2, -1, 1, 2, 1, 0, 1, 3];
const categories = ["Electronics", "Apparel", "Home & Garden", "Sporting Goods", "Books"];
const revenues = [312, 248, 196, 141, 87];
const data = Array.from({ length: 600 }, (_, i) => {
  const row = { [MONTH]: null, [VISITS]: null, [SIGNUPS]: null, [CATEGORY]: null, [REVENUE]: null,
                [PRICE]: null, [RATING]: null, [ORDER_VALUE]: null };
  if (i < months.length) { // monthly website visits and new signups, a seasonal trend
    row[MONTH] = months[i];
    row[VISITS] = Math.round(48 + seasonal[i] * 4 + i * 1.4 + randNormal(0, 1.6));
    row[SIGNUPS] = Math.round(180 + seasonal[i] * 12 + i * 3 + randNormal(0, 8));
  }
  if (i < categories.length) { // quarterly revenue by product category
    row[CATEGORY] = categories[i];
    row[REVENUE] = revenues[i];
  }
  if (i < 48) { // product price against customer rating
    const price = 8 + 290 * rand();
    const r = Math.min(5, Math.max(1, 3.1 + 0.0055 * price + randNormal(0, 0.45)));
    row[PRICE] = Math.round(price * 100) / 100;
    row[RATING] = Math.round(r * 10) / 10;
  }
  row[ORDER_VALUE] = Math.exp(randNormal(3.6, 0.55)); // right-skewed order values
  return row;
});

// Plot: reads only data and the constants above
const present = (column) => data.map((d) => d[column]).filter((v) => v != null);

// Panel 1: both series share the month categories
const monthLabels = present(MONTH);
const visitValues = data.filter((d) => d[MONTH] != null).map((d) => d[VISITS]);
const signupValues = data.filter((d) => d[MONTH] != null).map((d) => d[SIGNUPS]);

// Panel 2
const categoryLabels = present(CATEGORY);
const revenueValues = data.filter((d) => d[CATEGORY] != null).map((d) => d[REVENUE]);

// Panel 3
const pricePoints = data.filter((d) => d[PRICE] != null).map((d) => ({ x: d[PRICE], y: d[RATING] }));
const maxRating = Math.max(...pricePoints.map((p) => p.y));

// Panel 4: bin the order values into equal-width classes (core Highcharts has no histogram module)
const orderValues = present(ORDER_VALUE);
const binWidth = 20;
const binCount = Math.ceil(Math.max(...orderValues) / binWidth);
const binCounts = new Array(binCount).fill(0);
orderValues.forEach((v) => {
  binCounts[Math.min(binCount - 1, Math.floor(v / binWidth))] += 1;
});
const binLabels = binCounts.map((_, i) => `${i * binWidth}-${(i + 1) * binWidth}`);

// Every bottom-row panel reserves the same bottom margin so the plot areas line up
const bottomMargin = 104;

// Shared chart chrome for every panel
function baseOptions(type, panelTitle, xTitle, yTitle) {
  const axisTitle = (text) => ({ text, style: { color: t.inkSoft, fontSize: "16px" } });
  return {
    palette: { colorScheme: t.theme },
    chart: { type, backgroundColor: "transparent", animation: false,
             spacing: [10, 16, 10, 10], style: { fontFamily: "inherit" } },
    credits: { enabled: false },
    colors: t.palette,
    title: { text: panelTitle, style: { color: t.ink, fontSize: "18px", fontWeight: "600" }, margin: 12 },
    xAxis: { title: axisTitle(xTitle),
             lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
             labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
    yAxis: { title: axisTitle(yTitle),
             gridLineColor: t.grid, lineColor: t.inkSoft, tickColor: t.inkSoft, tickWidth: 1,
             labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
    legend: { enabled: false },
    plotOptions: { series: { animation: false } },
  };
}

// Panel 1: spline + column combo. SHARED x-axis (both series use the month categories)
// with INDEPENDENT y-axes (thousands of visits vs. raw signup counts). Panels 2-4 keep
// fully independent axes, so the grid shows both modes.
const panel1 = baseOptions("spline", "Monthly Visits & New Signups", MONTH, null);
panel1.xAxis.categories = monthLabels;
panel1.yAxis = [
  { ...panel1.yAxis, title: { ...panel1.yAxis.title, text: VISITS } },
  { ...panel1.yAxis, title: { ...panel1.yAxis.title, text: SIGNUPS }, gridLineColor: "transparent", opposite: true },
];
panel1.legend = { enabled: true, itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink } };
panel1.tooltip = {
  shared: true,
  formatter: function () {
    const lines = this.points.map((p) => `${p.series.name}: ${p.y}${p.series.name === "Visits" ? "k" : ""}`);
    return `<b>${this.x}</b><br/>${lines.join("<br/>")}`;
  },
};
panel1.series = [
  {
    name: "Visits", type: "spline", yAxis: 0, zIndex: 2,
    data: visitValues,
    color: t.palette[0],
    lineWidth: 2.5,
    marker: { radius: 4, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 },
  },
  {
    name: SIGNUPS, type: "column", yAxis: 1, zIndex: 1,
    data: signupValues,
    color: t.palette[1],
    opacity: 0.85,
    pointPadding: 0.2, groupPadding: 0.15, borderWidth: 0,
  },
];

// Panel 2: revenue by product category (horizontal bar)
const panel2 = baseOptions("bar", "Revenue by Category", CATEGORY, REVENUE);
panel2.chart.marginBottom = bottomMargin;
panel2.xAxis.categories = categoryLabels;
panel2.plotOptions.bar = { borderWidth: 0 };
panel2.tooltip = { formatter: function () { return `${this.point.category}: $${this.y}k`; } };
panel2.series = [{ name: "Revenue", data: revenueValues, colorByPoint: true }];

// Panel 3: price vs. customer rating (scatter), rating axis capped at the top of the 1-5 scale
const panel3 = baseOptions("scatter", "Price vs. Customer Rating", PRICE, RATING);
panel3.chart.marginBottom = bottomMargin;
panel3.yAxis.max = Math.ceil(maxRating);
panel3.yAxis.endOnTick = false;
panel3.tooltip = {
  formatter: function () { return `Price: $${this.x.toFixed(2)}<br/>Rating: ${this.y.toFixed(1)}`; },
};
panel3.series = [{
  name: "Products",
  data: pricePoints,
  marker: { symbol: "circle", radius: 4.5, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 },
}];

// Panel 4: order value distribution (histogram as binned columns)
const panel4 = baseOptions("column", "Order Value Distribution", ORDER_VALUE, "Number of orders");
panel4.chart.marginBottom = bottomMargin;
panel4.xAxis.categories = binLabels;
panel4.xAxis.labels.rotation = -45;
panel4.plotOptions.column = { pointPadding: 0, groupPadding: 0.04, borderWidth: 0 };
panel4.tooltip = { formatter: function () { return `$${this.point.category}: ${this.y} orders`; } };
panel4.series = [{ name: "Orders", data: binCounts, color: t.palette[0] }];

// Layout: shared header + an asymmetric grid of independently mounted panels
const root = document.getElementById("container");

const header = document.createElement("div");
header.style.cssText = `padding:18px 24px 4px; font-size:22px; font-weight:600; color:${t.ink}; font-family:inherit;`;
header.textContent = "subplot-grid · javascript · highcharts · anyplot.ai";
root.appendChild(header);

// 3-col x 2-row grid: panel 1 spans the full top row as the featured panel,
// the other three sit side by side below it.
const gridCols = 3;
const grid = document.createElement("div");
grid.style.cssText =
  `display:grid; grid-template-columns:repeat(${gridCols}, 1fr); grid-template-rows:1fr 1fr; ` +
  "gap:16px; margin:4px 20px 20px; height:calc(100% - 62px);";
root.appendChild(grid);

const panelSpecs = [
  { id: "panel-visits", column: "1 / -1", row: "1" },
  { id: "panel-revenue", column: "1", row: "2" },
  { id: "panel-price-rating", column: "2", row: "2" },
  { id: "panel-order-dist", column: "3", row: "2" },
];
panelSpecs.forEach(({ id, column, row }) => {
  const cell = document.createElement("div");
  cell.id = id;
  cell.style.cssText = `grid-column:${column}; grid-row:${row};`;
  grid.appendChild(cell);
});

Highcharts.chart("panel-visits", panel1);
Highcharts.chart("panel-revenue", panel2);
Highcharts.chart("panel-price-rating", panel3);
Highcharts.chart("panel-order-dist", panel4);
