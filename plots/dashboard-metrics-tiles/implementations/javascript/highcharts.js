// anyplot.ai
// dashboard-metrics-tiles: Real-Time Dashboard Tiles
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Deterministic generator: the browser has no seeded RNG
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Random walk of n points around `base` with a drift of `trend` per step
function history(seed, n, base, trend, noiseFrac) {
  const rand = lcg(seed);
  const values = [];
  let v = base;
  for (let i = 0; i < n; i++) {
    v += trend + (rand() - 0.5) * base * noiseFrac;
    values.push(Math.max(0, Math.round(v * 100) / 100));
  }
  return values;
}

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric_name
const VALUE = "Current value"; // role: current_value
const UNIT = "Unit";
const PERIOD = "Period";
const HISTORY = "History"; // role: history
const CHANGE = "Change (%)"; // role: change_percent
const LOWER_IS_BETTER = "Lower is better";
const STATUS = "Status"; // role: status

// Data: replace this block with your own records, one object per metric and period
const tileSpecs = [
  { name: "CPU Usage", value: 45, unit: "%", change: -5.2, lowerIsBetter: true, status: "good", seed: 1, base: 50, trend: -0.22, noise: 0.05 },
  { name: "Memory Usage", value: 72, unit: "%", change: 8.1, lowerIsBetter: true, status: "warning", seed: 2, base: 63, trend: 0.36, noise: 0.04 },
  { name: "Response Time", value: 120, unit: " ms", change: -15.4, lowerIsBetter: true, status: "good", seed: 3, base: 148, trend: -1.1, noise: 0.06 },
  { name: "Error Rate", value: 2.3, unit: "%", change: 24.0, lowerIsBetter: true, status: "critical", seed: 4, base: 1.6, trend: 0.028, noise: 0.18 },
  { name: "Active Users", value: 8412, unit: null, change: 12.3, lowerIsBetter: false, status: "good", seed: 5, base: 7180, trend: 55, noise: 0.03 },
  { name: "Throughput", value: 340, unit: " MB/s", change: 6.7, lowerIsBetter: false, status: "good", seed: 6, base: 305, trend: 1.6, noise: 0.05 },
];
const data = tileSpecs.flatMap((s) =>
  history(s.seed, 24, s.base, s.trend, s.noise).map((h, i) => ({
    [METRIC]: s.name,
    [VALUE]: s.value,
    [UNIT]: s.unit,
    [PERIOD]: i + 1,
    [HISTORY]: h,
    [CHANGE]: s.change,
    [LOWER_IS_BETTER]: s.lowerIsBetter,
    [STATUS]: s.status,
  })),
);

// Plot: reads only data and the constants above
// One tile per metric, in order of appearance; its rows are the sparkline history
const tiles = [...new Set(data.map((d) => d[METRIC]))].map((name) => {
  const rows = data.filter((d) => d[METRIC] === name);
  return { ...rows[0], rows, values: rows.map((d) => d[HISTORY]) };
});

// Status colors: green good, amber warning, matte red critical (non-ordinal semantic anchors)
const STATUS_COLOR = { good: t.palette[0], warning: t.amber, critical: t.palette[4] };
const STATUS_GLYPH = { good: "✓", warning: "!", critical: "✕" };
// The amber dot needs a dark glyph; white on amber is below 3:1
const GLYPH_COLOR = { good: "#FFFFFF", warning: "#1A1A17", critical: "#FFFFFF" };

const root = document.getElementById("container");

const header = document.createElement("div");
header.style.cssText = `padding:22px 28px 4px; font-size:22px; font-weight:600; color:${t.ink}; font-family:inherit;`;
header.textContent = "dashboard-metrics-tiles · javascript · highcharts · anyplot.ai";
root.appendChild(header);

// Grid columns follow the tile count: 2x2 for 4, 3x2 for 6, 3 columns beyond
const columns = tiles.length <= 4 ? 2 : 3;
const rows = Math.ceil(tiles.length / columns);
const grid = document.createElement("div");
grid.style.cssText =
  `display:grid; grid-template-columns:repeat(${columns}, 1fr); grid-template-rows:repeat(${rows}, 1fr); ` +
  "gap:22px; margin:14px 28px 28px; height:calc(100% - 90px);";
root.appendChild(grid);

tiles.forEach((d, index) => {
  const change = d[CHANGE];
  const isFavorable = d[LOWER_IS_BETTER] ? change < 0 : change > 0;
  const changeColor = isFavorable ? t.palette[0] : t.palette[4];
  const arrow = change >= 0 ? "▲" : "▼";

  const card = document.createElement("div");
  card.style.cssText = `background:${t.elevatedBg}; border-radius:14px; padding:22px 26px; display:flex; flex-direction:column; justify-content:flex-start;`;

  const headerRow = document.createElement("div");
  headerRow.style.cssText = "display:flex; align-items:center; justify-content:space-between;";
  const labelEl = document.createElement("span");
  labelEl.textContent = d[METRIC];
  labelEl.style.cssText = `font-size:15px; font-weight:500; color:${t.inkSoft}; letter-spacing:0.02em;`;
  const dotEl = document.createElement("span");
  dotEl.textContent = STATUS_GLYPH[d[STATUS]];
  dotEl.title = d[STATUS];
  dotEl.style.cssText = `width:24px; height:24px; border-radius:50%; background:${STATUS_COLOR[d[STATUS]]}; display:inline-flex; align-items:center; justify-content:center; font-size:15px; font-weight:700; line-height:1; color:${GLYPH_COLOR[d[STATUS]]};`;
  headerRow.appendChild(labelEl);
  headerRow.appendChild(dotEl);

  const valueRow = document.createElement("div");
  valueRow.style.cssText = "display:flex; align-items:baseline; gap:14px; margin-top:8px;";
  const valueEl = document.createElement("span");
  valueEl.textContent = (d[VALUE]?.toLocaleString("en-US") ?? "–") + (d[UNIT] ?? "");
  valueEl.style.cssText = `font-size:46px; font-weight:700; color:${t.ink}; line-height:1;`;
  const changeEl = document.createElement("span");
  changeEl.textContent = `${arrow} ${Math.abs(change).toFixed(1)}%`;
  changeEl.style.cssText = `font-size:17px; font-weight:600; color:${changeColor};`;
  valueRow.appendChild(valueEl);
  valueRow.appendChild(changeEl);

  const sparkEl = document.createElement("div");
  sparkEl.id = `spark-${index}`;
  sparkEl.style.cssText = "flex:1; min-height:64px; margin-top:8px;";

  card.appendChild(headerRow);
  card.appendChild(valueRow);
  card.appendChild(sparkEl);
  grid.appendChild(card);
});

// One Highcharts instance per tile, mounted after the DOM nodes are attached
// so Highcharts can measure each mount's size
tiles.forEach((d, index) => {
  const values = d.values;
  Highcharts.chart(`spark-${index}`, {
    palette: { colorScheme: t.theme },
    chart: {
      type: "area",
      backgroundColor: "transparent",
      animation: false,
      margin: [4, 2, 4, 2],
    },
    credits: { enabled: false },
    title: { text: null },
    xAxis: { visible: false },
    // A dashed plotLine at the period mean gives trend-vs-baseline context.
    // `visible` must stay true (default): Highcharts only wires up plotLines
    // during Axis#render(), which the chart skips for visible:false axes, so
    // the chrome is stripped by hand instead.
    yAxis: {
      min: Math.min(...values),
      max: Math.max(...values),
      startOnTick: false,
      endOnTick: false,
      lineWidth: 0,
      gridLineWidth: 0,
      tickLength: 0,
      labels: { enabled: false },
      title: { text: null },
      plotLines: [
        {
          value: values.reduce((sum, v) => sum + v, 0) / values.length,
          color: t.inkSoft,
          width: 1,
          dashStyle: "Dash",
          zIndex: 3,
        },
      ],
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
      series: {
        animation: false,
        enableMouseTracking: false,
        marker: { enabled: false },
        lineWidth: 2.5,
        threshold: null,
      },
      area: { fillOpacity: 0.16 },
    },
    series: [{ name: d[METRIC], data: values, color: STATUS_COLOR[d[STATUS]] }],
  });
});
