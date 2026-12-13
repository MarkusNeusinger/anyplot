// anyplot.ai
// heatmap-annotated: Annotated Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X_METRIC = "Metric (column)"; // role: x
const Y_METRIC = "Metric (row)"; // role: y
const CORRELATION = "Correlation"; // role: value

// Data: correlation matrix of weather metrics, one record per cell (symmetric, diagonal = 1)
const metrics = ["Temperature", "Humidity", "Wind Speed", "Pressure", "Rainfall", "Cloud Cover", "UV Index", "Visibility"];
const corr = [
  [1.0, -0.42, -0.08, 0.35, -0.3, -0.25, 0.81, 0.4],
  [-0.42, 1.0, 0.15, -0.38, 0.62, 0.55, -0.48, -0.52],
  [-0.08, 0.15, 1.0, -0.2, 0.28, 0.18, -0.05, -0.22],
  [0.35, -0.38, -0.2, 1.0, -0.45, -0.3, 0.25, 0.33],
  [-0.3, 0.62, 0.28, -0.45, 1.0, 0.7, -0.4, -0.6],
  [-0.25, 0.55, 0.18, -0.3, 0.7, 1.0, -0.65, -0.48],
  [0.81, -0.48, -0.05, 0.25, -0.4, -0.65, 1.0, 0.45],
  [0.4, -0.52, -0.22, 0.33, -0.6, -0.48, 0.45, 1.0],
];
const data = metrics.flatMap((row, i) =>
  metrics.map((col, j) => ({ [X_METRIC]: col, [Y_METRIC]: row, [CORRELATION]: corr[i][j] })),
);

// Plot: reads only data and the constants above
// Imprint diverging ramp (fields stops), sampled at even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const hex = (rgb) => "#" + rgb.map((c) => c.toString(16).padStart(2, "0")).join("");
const ramp = Array.from({ length: 256 }, (_, k) => hex(rampAt(t.divFields, k / 255)));

const rows = [...new Set(data.map((d) => d[Y_METRIC]))];
const cols = [...new Set(data.map((d) => d[X_METRIC]))];
const values = data.map((d) => d[CORRELATION]).filter((v) => v != null);
const limit = Math.max(...values.map(Math.abs));

// Strongest off-diagonal link, derived from the records
const offDiagonal = data.filter((d) => d[X_METRIC] !== d[Y_METRIC] && d[CORRELATION] != null);
const strongest = offDiagonal.reduce((a, b) => (Math.abs(b[CORRELATION]) > Math.abs(a[CORRELATION]) ? b : a));
const isStrongest = (d) =>
  (d[X_METRIC] === strongest[X_METRIC] && d[Y_METRIC] === strongest[Y_METRIC]) ||
  (d[X_METRIC] === strongest[Y_METRIC] && d[Y_METRIC] === strongest[X_METRIC]);

// Label ink follows the luminance of each cell's own ramp color
const labelInk = (v) => {
  const [r, g, b] = rampAt(t.divFields, (v + limit) / (2 * limit));
  return (r * 299 + g * 587 + b * 114) / 1000 > 140 ? "#1A1A17" : "#F0EFE8";
};

const toCell = (d) => ({
  value: [cols.indexOf(d[X_METRIC]), rows.indexOf(d[Y_METRIC]), d[CORRELATION]],
  label: { color: labelInk(d[CORRELATION]), fontWeight: isStrongest(d) ? 700 : 400 },
});
const present = data.filter((d) => d[CORRELATION] != null);
const cells = present.filter((d) => !isStrongest(d)).map(toCell);
const framed = present.filter(isStrongest).map(toCell);

// Color-bar tick labels: the bar is itemHeight tall and centered on the canvas
const BAR_HEIGHT = 360;
const barTop = window.ANYPLOT_SIZE.height / 2 - BAR_HEIGHT / 2;
const ticks = [-limit / 2, 0, limit / 2];
const tickLabels = ticks.map((v) => ({
  type: "text",
  left: window.ANYPLOT_SIZE.width - 66,
  top: barTop + ((limit - v) / (2 * limit)) * BAR_HEIGHT - 9,
  style: { text: v.toFixed(2), fill: t.inkSoft, fontSize: 13, textAlign: "left" },
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-annotated · javascript · echarts · anyplot.ai",
    subtext: `Strongest link: ${strongest[Y_METRIC]} ↔ ${strongest[X_METRIC]} (${strongest[CORRELATION].toFixed(2)})`,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: 175, right: 205, top: 135, bottom: 170 },
  xAxis: {
    type: "category",
    data: cols,
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, rotate: 40 },
  },
  yAxis: {
    type: "category",
    data: rows,
    inverse: true,
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
  },
  visualMap: {
    type: "continuous",
    min: -limit,
    max: limit,
    calculable: true,
    orient: "vertical",
    right: 15,
    top: "middle",
    itemHeight: 360,
    itemWidth: 18,
    precision: 2,
    text: [`${CORRELATION} (high)`, `${CORRELATION} (low)`],
    inRange: { color: ramp },
    textStyle: { color: t.inkSoft, fontSize: 13 },
  },
  graphic: tickLabels,
  series: [
    {
      type: "heatmap",
      data: cells,
      itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
      label: { show: true, formatter: (p) => p.value[2].toFixed(2), fontSize: 13 },
      emphasis: { itemStyle: { shadowBlur: 0, borderColor: t.ink, borderWidth: 2 } },
    },
    {
      // second series so the frame is drawn above every neighbouring cell
      type: "heatmap",
      data: framed,
      z: 3,
      itemStyle: { borderColor: t.ink, borderWidth: 4 },
      label: { show: true, formatter: (p) => p.value[2].toFixed(2), fontSize: 13 },
      emphasis: { itemStyle: { shadowBlur: 0, borderColor: t.ink, borderWidth: 4 } },
    },
  ],
});
