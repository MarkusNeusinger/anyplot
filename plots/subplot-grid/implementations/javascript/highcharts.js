// anyplot.ai
// subplot-grid: Subplot Grid Layout
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Constants: the plot type of each panel, in panel order (a panel beyond the list is a column chart)
const PANEL_TYPES = ["combo", "bar", "scatter", "histogram"];

// Columns: set these to your data's column names
const PANEL = "Panel";  // role: extra
const SERIES = "Series";  // role: extra
const X = "x";  // role: x
const Y = "y";  // role: y
const X_TITLE = "x title";  // role: extra
const Y_TITLE = "y title";  // role: extra

// Data: replace this block with your own records, one object per row. Panels keep their
// order of appearance; the first panel spans the top row of the grid.
const data = (() => {
  const rows = [];
  // Fixed-seed LCG (no seeded RNG in the browser)
  let s = 20260909;
  const rand = () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
  const randNormal = (mean, sd) => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const add = (panel, series, x, y, xTitle, yTitle) =>
    rows.push({ [PANEL]: panel, [SERIES]: series, [X]: x, [Y]: y, [X_TITLE]: xTitle, [Y_TITLE]: yTitle });

  // Panel 1: monthly website visits and new signups (shared month axis, two y scales)
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const seasonal = [1, 0, -1, -2, -2, -1, 1, 2, 1, 0, 1, 3];
  const visits = seasonal.map((v, i) => Math.round(48 + v * 4 + i * 1.4 + randNormal(0, 1.6)));
  const signups = seasonal.map((v, i) => Math.round(180 + v * 12 + i * 3 + randNormal(0, 8)));
  months.forEach((m, i) => add("Monthly Visits & New Signups", "Visits", m, visits[i], "Month", "Visits (thousands)"));
  months.forEach((m, i) => add("Monthly Visits & New Signups", "New signups", m, signups[i], "Month", "New signups"));

  // Panel 2: quarterly revenue by product category
  const categories = ["Electronics", "Apparel", "Home & Garden", "Sporting Goods", "Books"];
  const revenue = [312, 248, 196, 141, 87];
  categories.forEach((c, i) => add("Revenue by Category", "Revenue", c, revenue[i], "Product category", "Revenue (thousand $)"));

  // Panel 3: product price vs. customer rating
  for (let i = 0; i < 48; i++) {
    const price = 8 + 290 * rand();
    const r = Math.min(5, Math.max(1, 3.1 + 0.0055 * price + randNormal(0, 0.45)));
    add("Price vs. Customer Rating", "Products", String(Math.round(price * 100) / 100), Math.round(r * 10) / 10, "Price ($)", "Rating (1-5)");
  }

  // Panel 4: order values, right-skewed (the plot code bins them)
  for (let i = 0; i < 600; i++) {
    add("Order Value Distribution", "Orders", String(Math.exp(randNormal(3.6, 0.55))), null, "Order value ($)", "Number of orders");
  }
  return rows;
})();

// Plot: reads only data and the constants above
const FONT = { title: "18px", axisTitle: "16px", tick: "14px" };
const panels = [...new Set(data.map((d) => d[PANEL]))];

function panelOptions(panel, kind) {
  const rows = data.filter((d) => d[PANEL] === panel && d[X] != null);
  const names = [...new Set(rows.map((d) => d[SERIES]))];
  const axisTitle = (text) => ({ text, style: { color: t.inkSoft, fontSize: FONT.axisTitle } });
  const labels = { style: { color: t.inkSoft, fontSize: FONT.tick } };
  const axisLook = { lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid, labels };
  const opts = {
    palette: { colorScheme: t.theme },
    chart: { type: kind === "combo" ? "spline" : kind, backgroundColor: "transparent", animation: false,
             spacing: [10, 16, 10, 10], style: { fontFamily: "inherit" } },
    credits: { enabled: false },
    colors: t.palette,
    title: { text: panel, margin: 12, style: { color: t.ink, fontSize: FONT.title, fontWeight: "600" } },
    xAxis: { ...axisLook, title: axisTitle(rows[0][X_TITLE]) },
    yAxis: { ...axisLook, title: axisTitle(rows[0][Y_TITLE]), tickWidth: 1 },
    legend: names.length > 1
      ? { enabled: true, itemStyle: { color: t.inkSoft, fontSize: FONT.tick }, itemHoverStyle: { color: t.ink } }
      : { enabled: false },
    plotOptions: { series: { animation: false }, column: { borderWidth: 0 } },
  };

  if (kind === "histogram") {
    // Bin the raw values into about a dozen equal-width bins on a round width
    const values = rows.map((d) => Number(d[X])).filter(Number.isFinite);
    const width = Math.max(1, Math.ceil(Math.max(...values) / 12 / 5) * 5);
    const counts = new Array(Math.max(1, Math.ceil((Math.max(...values) + 1e-9) / width))).fill(0);
    values.forEach((v) => { counts[Math.floor(v / width)] += 1; });
    opts.chart.type = "column";
    opts.xAxis.categories = counts.map((_, i) => `${i * width}-${(i + 1) * width}`);
    opts.xAxis.labels = { ...labels, rotation: -45 };
    opts.plotOptions.column = { pointPadding: 0, groupPadding: 0.04, borderWidth: 0 };
    opts.tooltip = { formatter() { return `$${this.point.category}: ${this.y} orders`; } };
    opts.series = [{ name: names[0], data: counts, color: t.palette[0] }];
    return opts;
  }

  if (kind === "scatter") {
    opts.xAxis.gridLineWidth = 1;
    opts.tooltip = { formatter() { return `${this.x.toFixed(2)}<br/>${this.y.toFixed(1)}`; } };
    opts.series = names.map((name, i) => ({
      name,
      data: rows.filter((d) => d[SERIES] === name && d[Y] != null).map((d) => ({ x: Number(d[X]), y: d[Y] })).filter((p) => Number.isFinite(p.x)),
      marker: { symbol: "circle", radius: 5, fillColor: t.palette[i], lineColor: t.pageBg, lineWidth: 1 },
    }));
    return opts;
  }

  // Category-axis panels: bar and the spline + column combo
  opts.xAxis.categories = [...new Set(rows.map((d) => d[X]))];
  opts.tooltip = { shared: names.length > 1 };
  if (names.length > 1) {
    // Shared category axis, one independent y axis per series (the second on the right)
    opts.yAxis = names.map((name, i) => ({
      ...opts.yAxis,
      title: axisTitle(rows.find((d) => d[SERIES] === name)[Y_TITLE]),
      gridLineColor: i === 0 ? t.grid : "transparent",
      opposite: i > 0,
    }));
  }
  opts.series = names.map((name, i) => {
    const own = rows.filter((d) => d[SERIES] === name);
    const seriesType = kind === "combo" && i > 0 ? "column" : kind === "combo" ? "spline" : undefined;
    return {
      name,
      type: seriesType,
      yAxis: i,
      data: opts.xAxis.categories.map((c) => own.find((d) => d[X] === c)?.[Y] ?? null),
      colorByPoint: names.length === 1,
      color: names.length === 1 ? undefined : t.palette[i],
      ...(seriesType === "spline"
        ? { zIndex: 3, lineWidth: 2.5, marker: { radius: 4, fillColor: t.palette[i], lineColor: t.pageBg, lineWidth: 1 } }
        : { opacity: names.length > 1 ? 0.85 : 1, pointPadding: 0.2, groupPadding: 0.15 }),
    };
  });
  return opts;
}

// Layout: shared header + grid of independently mounted panels. The first panel is the
// featured hero spanning the top row; the rest sit side by side below it.
const root = document.getElementById("container");

const header = document.createElement("div");
header.style.cssText = `padding:18px 24px 4px; font-size:22px; font-weight:600; color:${t.ink}; font-family:inherit;`;
header.textContent = "subplot-grid · javascript · highcharts · anyplot.ai";
root.appendChild(header);

const gridCols = Math.max(1, panels.length - 1);
const grid = document.createElement("div");
grid.style.cssText =
  `display:grid; grid-template-columns:repeat(${gridCols}, 1fr); grid-template-rows:1fr 1fr; ` +
  "gap:16px; margin:4px 20px 20px; height:calc(100% - 62px);";
root.appendChild(grid);

panels.forEach((panel, i) => {
  const cell = document.createElement("div");
  cell.id = `panel-${i}`;
  cell.style.cssText = i === 0 ? "grid-column:1 / -1; grid-row:1;" : `grid-column:${i}; grid-row:2;`;
  grid.appendChild(cell);
  Highcharts.chart(cell.id, panelOptions(panel, PANEL_TYPES[i] ?? "column"));
});
