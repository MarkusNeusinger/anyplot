// anyplot.ai
// area-stacked-confidence: Stacked Area Chart with Confidence Bands
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: x
const SERIES = ["Solar", "Wind", "Natural Gas"]; // role: y
const LOWER = ["Solar lower bound", "Wind lower bound", "Natural Gas lower bound"]; // role: y_lower
const UPPER = ["Solar upper bound", "Wind upper bound", "Natural Gas upper bound"]; // role: y_upper
const Y_LABEL = "Energy Consumption (TWh)"; // role: extra

// Data: replace this block with your own records, one object per row
// Quarterly energy mix by source, TWh. Measurement uncertainty is narrow for
// the historical quarters and widens across the forecast horizon.
const QUARTER_COUNT = 24;
const FORECAST_START = 16;
const centers = [
  (i) => 38 + 3.4 * i + 5 * Math.sin(i / 3),
  (i) => 58 + 1.9 * i + 6 * Math.cos(i / 4),
  (i) => Math.max(20, 95 - 1.6 * i),
];
const data = Array.from({ length: QUARTER_COUNT }, (_, i) => {
  const pct = i < FORECAST_START ? 0.05 : 0.05 + ((i - (FORECAST_START - 1)) / (QUARTER_COUNT - FORECAST_START)) * 0.22;
  const row = { [QUARTER]: `Q${(i % 4) + 1} '${String(20 + Math.floor(i / 4))}` };
  SERIES.forEach((name, k) => {
    const value = centers[k](i);
    row[name] = value;
    row[LOWER[k]] = value * (1 - pct);
    row[UPPER[k]] = value * (1 + pct);
  });
  return row;
});

// Plot: reads only data and the constants above
const quarters = data.map((d) => d[QUARTER]);
const BAND_NAME = "Uncertainty band";

// Each group contributes 3 ECharts series: an invisible line pinning the
// band's lower edge, a translucent fill whose height is the band width (both
// share a private stack so the fill floats at the right height), and the
// opaque central stacked area. The band sits on the cumulative edge of its
// own series, so the bands follow the stack order of the central areas.
// ECharts paints all z:2 elements above all z:1 elements regardless of series
// order, so every band (z:2) outranks every opaque area (z:1).
// A lighter shade of a series colour (mixed toward white), so a band stays
// visible on its own opaque layer as well as on the layer above it
const mix = (hex, target, share) =>
  "#" +
  [0, 1, 2]
    .map((k) => {
      const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
      return Math.round(c + (target - c) * share).toString(16).padStart(2, "0");
    })
    .join("");
const lighten = (hex, share) => mix(hex, 255, share);
// The central line is darker than its layer on the light page, lighter on the dark page
const centerColor = (hex) => (window.ANYPLOT_THEME === "dark" ? mix(hex, 255, 0.55) : mix(hex, 0, 0.45));
const series = [];
SERIES.forEach((group, gi) => {
  const below = data.map((d) => SERIES.slice(0, gi).reduce((sum, g) => sum + (d[g] ?? 0), 0));
  const color = t.palette[gi];
  const bandColor = lighten(color, 0.6);
  series.push({
    type: "line",
    stack: `band${gi}`,
    data: data.map((d, i) => (d[LOWER[gi]] == null ? null : below[i] + d[LOWER[gi]])),
    lineStyle: { opacity: 0 },
    symbol: "none",
    silent: true,
    tooltip: { show: false },
    z: 2,
  });
  series.push({
    type: "line",
    stack: `band${gi}`,
    data: data.map((d) =>
      d[LOWER[gi]] == null || d[UPPER[gi]] == null ? null : d[UPPER[gi]] - d[LOWER[gi]]
    ),
    lineStyle: { opacity: 0 },
    symbol: "none",
    areaStyle: { color: bandColor, opacity: 0.4 },
    silent: true,
    tooltip: { show: false },
    z: 2,
  });
  series.push({
    name: group,
    type: "line",
    stack: "total",
    data: data.map((d) => d[group]),
    symbol: "none",
    itemStyle: { color },
    lineStyle: { opacity: 0 },
    areaStyle: { color, opacity: 1 },
    z: 1,
  });
  // Central value of the layer: drawn above the bands so the band never dims it
  series.push({
    type: "line",
    data: data.map((d, i) => (d[group] == null ? null : below[i] + d[group])),
    lineStyle: { width: 3, color: centerColor(color) },
    itemStyle: { color: centerColor(color) },
    symbol: "none",
    silent: true,
    tooltip: { show: false },
    z: 3,
  });
});
// Legend-only entry that explains the translucent bands
series.push({
  name: BAND_NAME,
  type: "line",
  data: [],
  itemStyle: { color: t.inkSoft, opacity: 0.35 },
  silent: true,
});

// Title sizing: scales down once the string runs past the 67-char baseline
const TITLE = "Energy Mix by Source · area-stacked-confidence · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / TITLE.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    subtext: "Shaded bands show measurement uncertainty; the range widens across the forecast horizon",
    left: "center",
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const d = data[params[0].dataIndex];
      const fmt = (v) => (v == null ? "–" : v.toFixed(1));
      const rows = SERIES.map(
        (name, k) =>
          `<div><span style="display:inline-block;width:10px;height:10px;background:${t.palette[k]};margin-right:6px"></span>${name}: <b>${fmt(d[name])}</b> TWh (band ${fmt(d[LOWER[k]])}–${fmt(d[UPPER[k]])})</div>`
      );
      return `<div>${d[QUARTER]}</div>${rows.join("")}`;
    },
  },
  legend: {
    data: [...SERIES, { name: BAND_NAME, icon: "rect" }],
    top: 92,
    itemWidth: 28,
    itemHeight: 16,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 110, right: 60, top: 145, bottom: 90 },
  xAxis: {
    type: "category",
    data: quarters,
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: Y_LABEL,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
