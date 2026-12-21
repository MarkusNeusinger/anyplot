// anyplot.ai
// bar-3d-categorical: 3D Bar Chart for Categorical Comparison
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-21
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const AZIMUTH = (45 * Math.PI) / 180; // view rotation around the vertical axis
const ELEVATION = (30 * Math.PI) / 180; // view angle above the base plane
const BAR_WIDTH = 0.62; // bar footprint as a share of its grid cell, the rest is the gap
const project = (x, y, z) => [
  x * Math.cos(AZIMUTH) - y * Math.sin(AZIMUTH),
  (x * Math.sin(AZIMUTH) + y * Math.cos(AZIMUTH)) * Math.sin(ELEVATION) + z * Math.cos(ELEVATION),
];
const rampAt = (stops, f) => {
  const g = Math.min(1, Math.max(0, f));
  const i = Math.max(1, stops.findIndex((s) => s[0] >= g));
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (g - p0) / (p1 - p0));
};
const spanAt = (poly, x) => {
  const ys = [];
  poly.forEach((p, i) => {
    const [a, b] = [p, poly[(i + 1) % poly.length]].sort((u, v) => u[0] - v[0]);
    if (x < a[0] - 1e-9 || x > b[0] + 1e-9) return;
    if (b[0] - a[0] < 1e-9) ys.push(a[1], b[1]);
    else ys.push(a[1] + ((b[1] - a[1]) * (x - a[0])) / (b[0] - a[0]));
  });
  return [Math.min(...ys), Math.max(...ys)];
};

// Columns: set these to your data's column names
const PRODUCT = "Product category"; // role: x_category
const REGION = "Sales region"; // role: y_category
const REVENUE = "Revenue (million USD)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [PRODUCT]: "Accessories", [REGION]: "Latin America", [REVENUE]: 3.2 },
  { [PRODUCT]: "Accessories", [REGION]: "Europe", [REVENUE]: 8.2 },
  { [PRODUCT]: "Accessories", [REGION]: "North America", [REVENUE]: 9.6 },
  { [PRODUCT]: "Accessories", [REGION]: "Asia Pacific", [REVENUE]: 13.5 },
  { [PRODUCT]: "Wearables", [REGION]: "Latin America", [REVENUE]: 4.1 },
  { [PRODUCT]: "Wearables", [REGION]: "Europe", [REVENUE]: 10.9 },
  { [PRODUCT]: "Wearables", [REGION]: "North America", [REVENUE]: 12.4 },
  { [PRODUCT]: "Wearables", [REGION]: "Asia Pacific", [REVENUE]: 16.8 },
  { [PRODUCT]: "Tablets", [REGION]: "Latin America", [REVENUE]: 6.3 },
  { [PRODUCT]: "Tablets", [REGION]: "Europe", [REVENUE]: 15.2 },
  { [PRODUCT]: "Tablets", [REGION]: "North America", [REVENUE]: 18.7 },
  { [PRODUCT]: "Tablets", [REGION]: "Asia Pacific", [REVENUE]: 24.9 },
  { [PRODUCT]: "Laptops", [REGION]: "Latin America", [REVENUE]: 14.6 },
  { [PRODUCT]: "Laptops", [REGION]: "Europe", [REVENUE]: 36.8 },
  { [PRODUCT]: "Laptops", [REGION]: "North America", [REVENUE]: 42.5 },
  { [PRODUCT]: "Laptops", [REGION]: "Asia Pacific", [REVENUE]: 48.2 },
  { [PRODUCT]: "Smartphones", [REGION]: "Latin America", [REVENUE]: 22.4 },
  { [PRODUCT]: "Smartphones", [REGION]: "Europe", [REVENUE]: 47.3 },
  { [PRODUCT]: "Smartphones", [REGION]: "North America", [REVENUE]: 55.1 },
  { [PRODUCT]: "Smartphones", [REGION]: "Asia Pacific", [REVENUE]: 68.9 },
];

// Plot: reads only data and the constants above
const products = [...new Set(data.map((d) => d[PRODUCT]).filter((v) => v != null))];
const regions = [...new Set(data.map((d) => d[REGION]).filter((v) => v != null))];
const rows = data.filter((d) => d[PRODUCT] != null && d[REGION] != null && d[REVENUE] != null);
const nx = products.length;
const ny = regions.length;

// Value axis: a round 1-2-5 step from the data's maximum, starting at zero
const maxValue = Math.max(0, ...rows.map((d) => d[REVENUE]));
const rawStep = maxValue > 0 ? maxValue / 5 : 1;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 2.5, 5, 10].find((m) => m * magnitude >= rawStep) * magnitude;
const topValue = Math.max(step, Math.ceil(maxValue / step - 1e-9) * step);
const ticks = Array.from({ length: Math.round(topValue / step) + 1 }, (_, k) => k * step);
const decimals = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
const zScale = (0.95 * (nx + ny)) / 2 / topValue; // world height per unit of value

const darkInk = t.theme === "light" ? t.ink : t.pageBg;
const lightInk = t.theme === "light" ? t.pageBg : t.ink;
const inkOn = (color) => {
  const lum = Highcharts.color(color)
    .rgba.slice(0, 3)
    .map((c) => (c / 255 <= 0.03928 ? c / 255 / 12.92 : ((c / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lum[0] + 0.7152 * lum[1] + 0.0722 * lum[2] > 0.2 ? darkInk : lightInk;
};

const faceSeries = (poly, color, key) => {
  const xs = [...new Set(poly.map((p) => +p[0].toFixed(9)))].sort((a, b) => a - b);
  const spans = xs.map((x) => spanAt(poly, x));
  const face = { type: "area", stack: key, lineWidth: 0, enableMouseTracking: false };
  return [
    { ...face, data: xs.map((x, i) => [x, spans[i][0]]), fillColor: "transparent" },
    { ...face, data: xs.map((x, i) => [x, spans[i][1] - spans[i][0]]), fillColor: color },
  ];
};
const lineSeries = (points, color, width) => ({
  type: "line",
  data: points.map((p) => project(...p)),
  color,
  lineWidth: width,
  enableMouseTracking: false,
});
const labelSeries = (points, style) => ({
  type: "scatter",
  data: points,
  marker: { enabled: false },
  enableMouseTracking: false,
  dataLabels: { enabled: true, format: "{point.name}", allowOverlap: true, crop: false, overflow: "allow", ...style },
});

const series = [];

// Base plane, back walls and their value gridlines
series.push(...faceSeries([[0, 0, 0], [nx, 0, 0], [nx, ny, 0], [0, ny, 0]].map((p) => project(...p)), t.elevatedBg, "base"));
ticks.forEach((v) => {
  const z = v * zScale;
  series.push(lineSeries([[0, ny, z], [nx, ny, z], [nx, 0, z]], t.grid, 1));
});
for (let i = 0; i <= nx; i += 1) series.push(lineSeries([[i, 0, 0], [i, ny, 0]], t.grid, 1));
for (let j = 0; j <= ny; j += 1) series.push(lineSeries([[0, j, 0], [nx, j, 0]], t.grid, 1));
[[0, ny], [nx, ny], [nx, 0]].forEach(([x, y]) =>
  series.push(lineSeries([[x, y, 0], [x, y, topValue * zScale]], t.inkSoft, 1)),
);

// Bars, drawn from the back to the front so nearer faces cover farther ones
const xFaceAt = Math.sin(AZIMUTH) > 0 ? 0 : 1;
const yFaceAt = Math.cos(AZIMUTH) > 0 ? 0 : 1;
const bars = rows
  .map((d) => {
    const cx = products.indexOf(d[PRODUCT]) + 0.5;
    const cy = regions.indexOf(d[REGION]) + 0.5;
    return { d, cx, cy, depth: cx * Math.sin(AZIMUTH) + cy * Math.cos(AZIMUTH) };
  })
  .sort((a, b) => b.depth - a.depth);
const tops = [];
const labelOnTop = { align: "center", verticalAlign: "middle", style: { fontSize: "13px", fontWeight: "600", textOutline: "none" } };
bars.forEach(({ d, cx, cy }, k) => {
  const [x0, x1, y0, y1] = [cx - BAR_WIDTH / 2, cx + BAR_WIDTH / 2, cy - BAR_WIDTH / 2, cy + BAR_WIDTH / 2];
  const h = Math.max(0, d[REVENUE]) * zScale;
  const xf = xFaceAt ? x1 : x0;
  const yf = yFaceAt ? y1 : y0;
  const color = rampAt(t.seqMarks, d[REVENUE] / topValue);
  const faces = [
    [[[xf, y0, 0], [xf, y1, 0], [xf, y1, h], [xf, y0, h]], Highcharts.color(color).brighten(-0.1).get()],
    [[[x0, yf, 0], [x1, yf, 0], [x1, yf, h], [x0, yf, h]], Highcharts.color(color).brighten(-0.2).get()],
    [[[x0, y0, h], [x1, y0, h], [x1, y1, h], [x0, y1, h]], color],
  ];
  const shapes = faces.map(([poly]) => poly.map((p) => project(...p)));
  faces.forEach(([, fill], f) => series.push(...faceSeries(shapes[f], fill, `bar${k}-${f}`)));
  const [px, py] = project(cx, cy, h);
  tops.push({ x: px, y: py, name: d[REVENUE].toFixed(1), color, product: d[PRODUCT], region: d[REGION], shapes });
});

// Value labels on the bar tops whose centre no nearer bar covers; every bar keeps its tooltip
const covered = (k) =>
  tops.slice(k + 1).some((b) =>
    b.shapes.some((poly) => {
      const [lo, hi] = spanAt(poly, tops[k].x);
      return tops[k].y >= lo && tops[k].y <= hi;
    }),
  );
series.push({
  ...labelSeries(
    tops.map(({ shapes, ...p }, k) => ({ ...p, dataLabels: { enabled: !covered(k), style: { color: inkOn(p.color) } } })),
    labelOnTop,
  ),
  enableMouseTracking: true,
  tooltip: { headerFormat: "", pointFormat: `{point.product} · {point.region}<br/>${REVENUE}: <b>{point.name}</b>` },
});

// Category labels along the two front edges, value ticks along the left wall edge
const edgeOffset = 0.22;
series.push(
  labelSeries(
    products.map((p, i) => ({ x: project(i + 0.5, -edgeOffset, 0)[0], y: project(i + 0.5, -edgeOffset, 0)[1], name: p })),
    { align: "left", verticalAlign: "top", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" } },
  ),
  labelSeries(
    regions.map((r, j) => ({ x: project(-edgeOffset, j + 0.5, 0)[0], y: project(-edgeOffset, j + 0.5, 0)[1], name: r })),
    { align: "right", verticalAlign: "top", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" } },
  ),
  labelSeries(
    ticks.map((v) => ({ x: project(0, ny, v * zScale)[0], y: project(0, ny, v * zScale)[1], name: v.toFixed(decimals) })),
    { align: "right", verticalAlign: "middle", x: -8, style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" } },
  ),
);

// Axis titles beyond the labels
const titleStyle = { color: t.inkSoft, fontSize: "16px", fontWeight: "600", textOutline: "none" };
const [xtx, xty] = project(nx / 2, -1.25, 0);
const [ytx, yty] = project(-1.25, ny / 2, 0);
const [vtx, vty] = project(0, ny, topValue * zScale);
series.push(
  labelSeries([{ x: xtx, y: xty, name: PRODUCT }], { align: "left", verticalAlign: "top", style: titleStyle }),
  labelSeries([{ x: ytx, y: yty, name: REGION }], { align: "right", verticalAlign: "top", style: titleStyle }),
  labelSeries([{ x: vtx, y: vty, name: REVENUE }], { align: "center", verticalAlign: "bottom", y: -18, style: titleStyle }),
);

// Equal screen units on both axes, so the projection is not distorted
const margin = [70, 40, 30, 40];
const plotW = 1600 - margin[1] - margin[3];
const plotH = 900 - margin[0] - margin[2];
const corners = [[0, 0, 0], [nx, 0, 0], [nx, ny, 0], [0, ny, 0], [0, ny, topValue * zScale], [nx, ny, topValue * zScale]].map((p) => project(...p));
const sxs = corners.map((p) => p[0]);
const sys = corners.map((p) => p[1]);
const padX = 0.18 * (Math.max(...sxs) - Math.min(...sxs));
let [xMin, xMax] = [Math.min(...sxs) - padX, Math.max(...sxs) + padX * 1.25];
let [yMin, yMax] = [Math.min(...sys) - 0.12 * (Math.max(...sys) - Math.min(...sys)), Math.max(...sys) * 1.04];
const unit = Math.max((xMax - xMin) / plotW, (yMax - yMin) / plotH);
const growX = (unit * plotW - (xMax - xMin)) / 2;
const growY = (unit * plotH - (yMax - yMin)) / 2;
[xMin, xMax, yMin, yMax] = [xMin - growX, xMax + growX, yMin - growY, yMax + growY];

// Color bar for the value ramp, at the right edge of the plot
const cbX0 = Math.max(...sxs) + padX * 0.7;
const cbX1 = cbX0 + 18 * unit;
const cbY0 = yMin + 0.3 * (yMax - yMin);
const cbY1 = yMax - 0.12 * (yMax - yMin);
const cbAt = (v) => cbY0 + (v / topValue) * (cbY1 - cbY0);
const colorBar = faceSeries([[cbX0, cbY0], [cbX1, cbY0], [cbX1, cbY1], [cbX0, cbY1]], {
  linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 },
  stops: t.seqMarks,
}, "colorbar");
series.push(
  ...colorBar,
  labelSeries(ticks.map((v) => ({ x: cbX1, y: cbAt(v), name: v.toFixed(decimals) })), {
    align: "left",
    verticalAlign: "middle",
    x: 6,
    style: { color: t.inkSoft, fontSize: "13px", fontWeight: "400", textOutline: "none" },
  }),
  labelSeries([{ x: (cbX0 + cbX1) / 2, y: cbY1, name: "Bar color:<br/>revenue" }], {
    align: "center",
    verticalAlign: "bottom",
    y: -10,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600", textOutline: "none" },
  }),
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, margin, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Revenue by Region · bar-3d-categorical · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
  },
  legend: { enabled: false },
  xAxis: { visible: false, min: xMin, max: xMax, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: {
    visible: false,
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    reversedStacks: false,
  },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink, fontSize: "14px" } },
  plotOptions: {
    series: {
      animation: false,
      cropThreshold: Infinity,
      marker: { enabled: false },
      states: { hover: { enabled: false }, inactive: { enabled: false } },
    },
    area: { stacking: "normal", threshold: 0 },
  },
  series,
});
