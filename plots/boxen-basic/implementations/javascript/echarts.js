// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME === "dark" ? "dark" : "light";
const INK_MUTED = THEME === "dark" ? "#A8A79F" : "#6B6A63"; // Imprint "muted" anchor — theme-adaptive, not in ANYPLOT_TOKENS

// Constants
// 4 nested levels (quartiles -> 32nds) reveal tail shape without crowding the legend;
// deeper levels would add boxes too thin to read at this size.
const LEVEL_META = [
  { label: "Quartiles (25–75%)", widthFrac: 0.55, opacity: 1.0 },
  { label: "Eighths (12.5–87.5%)", widthFrac: 0.42, opacity: 0.75 },
  { label: "Sixteenths (6.25–93.75%)", widthFrac: 0.3, opacity: 0.55 },
  { label: "32nds (3.1–96.9%)", widthFrac: 0.2, opacity: 0.4 },
];
const LEVEL_COUNT = LEVEL_META.length;

// Columns: set these to your data's column names
const ENDPOINT = "Endpoint"; // role: category
const RESPONSE = "Response time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
// (seeded LCG + Box-Muller: right-skewed response times per API endpoint)
const data = (() => {
  const rows = [];
  const endpoints = [
    { name: "/api/search", mu: 4.6, sigma: 0.45 },
    { name: "/api/checkout", mu: 5.0, sigma: 0.35 },
    { name: "/api/orders", mu: 4.3, sigma: 0.55 },
    { name: "/api/users", mu: 3.9, sigma: 0.3 },
  ];
  const makeLcg = (seed) => {
    let state = seed;
    return () => {
      state = (state * 1664525 + 1013904223) % 4294967296;
      return state / 4294967296;
    };
  };
  const rand = makeLcg(42);
  for (const { name, mu, sigma } of endpoints) {
    for (let i = 0; i < 2000; i++) {
      const u1 = Math.max(rand(), 1e-9);
      const u2 = rand();
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      rows.push({ [ENDPOINT]: name, [RESPONSE]: Math.exp(mu + sigma * z) });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const endpoints = [...new Set(data.map((d) => d[ENDPOINT]))];
const datasets = endpoints.map((name) =>
  data
    .filter((d) => d[ENDPOINT] === name && d[RESPONSE] != null)
    .map((d) => d[RESPONSE])
    .sort((a, b) => a - b),
);

// Letter values by depth halving: depth d -> (floor(d) + 1) / 2, from the median outward
function letterValues(sorted) {
  const n = sorted.length;
  const medianDepth = (n + 1) / 2;
  const median =
    n % 2 === 0 ? (sorted[n / 2 - 1] + sorted[n / 2]) / 2 : sorted[Math.floor(medianDepth) - 1];
  const levels = [];
  let depth = medianDepth;
  for (let k = 0; k < LEVEL_COUNT; k++) {
    depth = (Math.floor(depth) + 1) / 2;
    const lowIdx = Math.max(0, Math.floor(depth) - 1);
    const highIdx = Math.min(n - 1, n - Math.floor(depth));
    levels.push({ low: sorted[lowIdx], high: sorted[highIdx] });
  }
  return { median, levels };
}
const stats = datasets.map(letterValues);

// Custom-series renderers: ECharts has no boxenplot series
function renderBox(params, api) {
  const categoryIndex = api.value(0);
  const low = api.value(1);
  const high = api.value(2);
  const boxWidth = api.size([1, 0])[0] * api.value(3);
  const lowPoint = api.coord([categoryIndex, low]);
  const highPoint = api.coord([categoryIndex, high]);
  return {
    type: "rect",
    shape: {
      x: lowPoint[0] - boxWidth / 2,
      y: highPoint[1],
      width: boxWidth,
      height: Math.max(lowPoint[1] - highPoint[1], 1),
    },
    style: api.style(),
  };
}
function renderMedian(params, api) {
  const boxWidth = api.size([1, 0])[0] * api.value(2);
  const center = api.coord([api.value(0), api.value(1)]);
  const thickness = 4;
  return {
    type: "rect",
    shape: { x: center[0] - boxWidth / 2, y: center[1] - thickness / 2, width: boxWidth, height: thickness },
    style: api.style(),
  };
}
function renderOutlier(params, api) {
  const bandWidth = api.size([1, 0])[0];
  const center = api.coord([api.value(0), api.value(1)]);
  return {
    type: "circle",
    shape: { cx: center[0] + api.value(2) * bandWidth * 0.28, cy: center[1], r: 4 },
    style: api.style(),
  };
}

// Opaque level fill: the brand green mixed toward the page color by the level's strength,
// so each level reads as one tone matching its legend swatch (no see-through compositing)
function shade(fg, bg, strength) {
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(bg, k) + (ch(fg, k) - ch(bg, k)) * strength).toString(16).padStart(2, "0")).join("");
}

// Boxes are pushed narrowest-first so the widest (quartile) box paints last and
// sits on top, producing the classic stepped/nested letter-value silhouette.
const boxSeries = [];
for (let levelIdx = LEVEL_COUNT - 1; levelIdx >= 0; levelIdx--) {
  const meta = LEVEL_META[levelIdx];
  boxSeries.push({
    name: meta.label,
    type: "custom",
    renderItem: renderBox,
    itemStyle: { color: shade(t.palette[0], t.pageBg, meta.opacity) },
    data: stats.map((s, catIdx) => [catIdx, s.levels[levelIdx].low, s.levels[levelIdx].high, meta.widthFrac]),
    tooltip: {
      formatter: (p) =>
        `${endpoints[p.value[0]]}<br/>${meta.label}: ${p.value[1].toFixed(0)}–${p.value[2].toFixed(0)} ms`,
    },
  });
}
const medianSeries = {
  name: "Median",
  type: "custom",
  renderItem: renderMedian,
  itemStyle: { color: t.ink },
  data: stats.map((s, catIdx) => [catIdx, s.median, LEVEL_META[0].widthFrac]),
  tooltip: { formatter: (p) => `${endpoints[p.value[0]]}<br/>Median: ${p.value[1].toFixed(0)} ms` },
};

// Observations beyond the deepest letter value; horizontal jitter from a golden-ratio sequence
const outlierPoints = [];
datasets.forEach((sorted, catIdx) => {
  const outerLevel = stats[catIdx].levels[LEVEL_COUNT - 1];
  sorted.forEach((value, i) => {
    if (value < outerLevel.low || value > outerLevel.high) {
      outlierPoints.push([catIdx, value, ((i * 0.6180339887) % 1) * 2 - 1]);
    }
  });
});
const outlierSeries = {
  name: "Outliers",
  type: "custom",
  renderItem: renderOutlier,
  itemStyle: { color: INK_MUTED, opacity: 0.6 },
  data: outlierPoints,
  tooltip: { formatter: (p) => `${endpoints[p.value[0]]}<br/>${p.value[1].toFixed(0)} ms` },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "boxen-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    top: 52,
    data: [...LEVEL_META.map((m) => m.label), "Median", "Outliers"],
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 13,
  },
  tooltip: { trigger: "item" },
  grid: { left: 110, right: 60, top: 140, bottom: 90 },
  xAxis: {
    type: "category",
    data: endpoints,
    name: ENDPOINT,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: RESPONSE,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [...boxSeries, medianSeries, outlierSeries],
});
