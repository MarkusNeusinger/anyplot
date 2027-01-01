// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Letter values: successively narrower boxes covering wider tail coverage.
const LEVELS = [
  { depth: 0.25, width: 70, label: "Quartiles (50%)" },
  { depth: 0.125, width: 58, label: "Eighths (75%)" },
  { depth: 0.0625, width: 46, label: "Sixteenths (87.5%)" },
  { depth: 0.03125, width: 34, label: "32nds (93.75%)" },
  { depth: 0.015625, width: 22, label: "64ths (96.9%)" },
];

// Columns: set these to your data's column names
const ENDPOINT = "Endpoint"; // role: category
const LATENCY = "Response Time (ms)"; // role: value

// Data: replace this block with your own records, one object per request
const data = (() => {
  const rows = [];
  let state = 20260901;
  const uniform = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const normal = () => {
    const u1 = Math.max(uniform(), 1e-12);
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * uniform());
  };
  const endpoints = [
    { name: "Auth", mu: Math.log(80), sigma: 0.32 },
    { name: "Search", mu: Math.log(150), sigma: 0.55 },
    { name: "Checkout", mu: Math.log(220), sigma: 0.4 },
    { name: "Recommend", mu: Math.log(95), sigma: 0.62 },
  ];
  for (const e of endpoints) {
    for (let i = 0; i < 2000; i++) {
      rows.push({ [ENDPOINT]: e.name, [LATENCY]: Math.exp(e.mu + e.sigma * normal()) });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
function quantile(sorted, p) {
  const idx = p * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

const categories = [...new Set(data.map((d) => d[ENDPOINT]))];
const distributions = categories.map((name) =>
  data
    .filter((d) => d[ENDPOINT] === name && d[LATENCY] != null)
    .map((d) => d[LATENCY])
    .sort((a, b) => a - b),
);

const deepest = LEVELS[LEVELS.length - 1];
// Opaque shade per level: ordered steps of the Imprint sequential marks ramp,
// starting at the brand green for the quartiles and receding toward the tails
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};
const rampStart = t.seqMarks.find(([, hex]) => hex === t.palette[0])[0];
const levelShade = (levelIndex) =>
  rampAt(t.seqMarks, rampStart + ((1 - rampStart) * 0.8 * levelIndex) / (LEVELS.length - 1));
const fmt = (v) => Math.round(v).toLocaleString("en-US");

// One floating-column pair (invisible base + shaded box) per level, stacked per
// category with grouping disabled so every level shares the category's x
// position; the narrower widths layer on top into the nested silhouette.
const boxSeries = [];
LEVELS.forEach((level, levelIndex) => {
  const lows = distributions.map((sorted) => quantile(sorted, level.depth));
  const highs = distributions.map((sorted) => quantile(sorted, 1 - level.depth));
  boxSeries.push({
    type: "column",
    name: `${level.label} base`,
    data: lows,
    stack: `level${levelIndex}`,
    grouping: false,
    pointPlacement: 0,
    pointWidth: level.width,
    zIndex: LEVELS.length - levelIndex,
    color: "transparent",
    borderWidth: 0,
    enableMouseTracking: false,
    showInLegend: false,
  });
  boxSeries.push({
    type: "column",
    name: level.label,
    data: highs.map((h, i) => ({
      y: h - lows[i],
      custom: { low: lows[i], high: h, level: level.label },
    })),
    stack: `level${levelIndex}`,
    grouping: false,
    pointPlacement: 0,
    pointWidth: level.width,
    zIndex: LEVELS.length - levelIndex,
    color: levelShade(levelIndex),
    borderWidth: 1,
    borderColor: t.pageBg,
    borderRadius: 0,
  });
});

// Outliers: every observation beyond the deepest letter value, spread
// horizontally by a fixed low-discrepancy offset within its category
const outlierPoints = [];
distributions.forEach((sorted, categoryIndex) => {
  const lowBound = quantile(sorted, deepest.depth);
  const highBound = quantile(sorted, 1 - deepest.depth);
  let k = 0;
  sorted.forEach((value) => {
    if (value < lowBound || value > highBound) {
      k += 1;
      outlierPoints.push({
        x: categoryIndex + (((k * 0.6180339887) % 1) - 0.5) * 0.55,
        y: value,
        custom: { endpoint: categories[categoryIndex] },
      });
    }
  });
});

const medianPoints = distributions.map((sorted, categoryIndex) => ({
  x: categoryIndex,
  y: quantile(sorted, 0.5),
  custom: { endpoint: categories[categoryIndex] },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "boxen-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Simulated request latency · n = ${data.length.toLocaleString("en-US")} requests`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: ENDPOINT, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  tooltip: {
    useHTML: false,
    formatter() {
      const c = this.point.custom;
      if (this.series.type === "column") {
        return `<b>${this.point.category}</b><br/>${c.level}<br/>${LATENCY}: ${fmt(c.low)}–${fmt(c.high)}`;
      }
      return `<b>${c.endpoint}</b><br/>${this.series.name}<br/>${LATENCY}: ${fmt(this.y)}`;
    },
  },
  yAxis: {
    reversedStacks: false,
    title: { text: LATENCY, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: { pointPadding: 0, groupPadding: 0.3, stacking: "normal" },
  },
  series: [
    ...boxSeries,
    {
      type: "scatter",
      name: "Outliers",
      data: outlierPoints,
      color: Highcharts.color(t.inkSoft).setOpacity(0.75).get("rgba"),
      marker: { radius: 4, lineWidth: 0 },
      zIndex: LEVELS.length + 1,
    },
    {
      type: "scatter",
      name: "Median",
      data: medianPoints,
      color: t.ink,
      marker: {
        symbol: "diamond",
        radius: 7,
        lineWidth: 1,
        lineColor: t.pageBg,
      },
      zIndex: LEVELS.length + 2,
    },
  ],
});
