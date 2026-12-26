// anyplot.ai
// heatmap-basic: Basic Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Feature";  // role: x
const Y = "Feature compared with";  // role: y
const VALUE = "Correlation (r)";  // role: value

// Data: replace this block with your own records, one object per cell.
// Customer-feature correlation matrix (12 features), grouped semantically so
// block structure shows up: demographics, engagement, friction, outcomes.
const names = [
  "Age", "Income", "Tenure",
  "Spend", "Visits", "Engagement",
  "Returns", "Discount", "Support",
  "Satisfaction", "NPS", "Churn",
];
const corr = [
  [ 1.00,  0.42,  0.51, -0.12,  0.05, -0.18,  0.09,  0.22, -0.31,  0.27,  0.15, -0.34],
  [ 0.42,  1.00,  0.61,  0.55,  0.18,  0.21, -0.05, -0.42, -0.22,  0.38,  0.31, -0.41],
  [ 0.51,  0.61,  1.00,  0.36,  0.29,  0.45, -0.18, -0.27, -0.16,  0.51,  0.44, -0.58],
  [-0.12,  0.55,  0.36,  1.00,  0.71,  0.64,  0.32, -0.55, -0.08,  0.42,  0.39, -0.46],
  [ 0.05,  0.18,  0.29,  0.71,  1.00,  0.82,  0.21, -0.34,  0.12,  0.51,  0.48, -0.55],
  [-0.18,  0.21,  0.45,  0.64,  0.82,  1.00,  0.17, -0.28,  0.04,  0.62,  0.58, -0.67],
  [ 0.09, -0.05, -0.18,  0.32,  0.21,  0.17,  1.00,  0.11, -0.12, -0.05, -0.08,  0.13],
  [ 0.22, -0.42, -0.27, -0.55, -0.34, -0.28,  0.11,  1.00,  0.18, -0.39, -0.31,  0.42],
  [-0.31, -0.22, -0.16, -0.08,  0.12,  0.04, -0.12,  0.18,  1.00, -0.41, -0.38,  0.51],
  [ 0.27,  0.38,  0.51,  0.42,  0.51,  0.62, -0.05, -0.39, -0.41,  1.00,  0.78, -0.71],
  [ 0.15,  0.31,  0.44,  0.39,  0.48,  0.58, -0.08, -0.31, -0.38,  0.78,  1.00, -0.65],
  [-0.34, -0.41, -0.58, -0.46, -0.55, -0.67,  0.13,  0.42,  0.51, -0.71, -0.65,  1.00],
];
const data = names.flatMap((y, i) => names.map((x, j) => ({ [X]: x, [Y]: y, [VALUE]: corr[i][j] })));

// Plot: reads only data and the constants above
const features = [...new Set(data.map((d) => d[X]))];
const rows = [...new Set(data.map((d) => d[Y]))];
const values = data.map((d) => d[VALUE]).filter((v) => v != null);
const limit = Math.max(...values.map(Math.abs));

// Imprint diverging ramp (fields stops, midpoint on 0), sampled at 256 even steps
// because visualMap takes evenly spaced colors only.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const divRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.divFields, k / 255));

// In-cell numbers take the dark or the light ink, whichever contrasts more with their cell.
const lum = (hex) => {
  const lin = (k) => { const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const contrast = (a, b) => (Math.max(lum(a), lum(b)) + 0.05) / (Math.min(lum(a), lum(b)) + 0.05);
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#FAF8F1";
const cells = data.map((d) => {
  const v = d[VALUE];
  const fill = divRamp[Math.round(((v + limit) / (2 * limit)) * 255)];
  const color = contrast(fill, DARK_INK) >= contrast(fill, LIGHT_INK) ? DARK_INK : LIGHT_INK;
  return { value: [features.indexOf(d[X]), rows.indexOf(d[Y]), v], label: { color } };
});

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
// Imprint diverging colormap (matte-red → theme midpoint → blue) for signed data.
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 26, fontWeight: "normal" },
  },
  grid: [
    { left: 150, right: 180, top: 110, bottom: 140, containLabel: false },
    // Slot beside the color bar that carries its tick labels and title.
    { left: 1118, width: 22, top: 340, height: 520, containLabel: false },
  ],
  xAxis: [{
    type: "category",
    data: features,
    axisLabel: { color: t.inkSoft, fontSize: 16, rotate: 35, margin: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
    splitLine: { show: false },
  }, { type: "value", gridIndex: 1, show: false }],
  yAxis: [{
    type: "category",
    data: rows,
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 16, margin: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
    splitLine: { show: false },
  }, {
    type: "value",
    gridIndex: 1,
    position: "right",
    min: -limit,
    max: limit,
    interval: 0.5,
    name: VALUE,
    nameLocation: "end",
    nameGap: 18,
    nameTextStyle: { color: t.ink, fontSize: 16, align: "center" },
    axisLabel: { color: t.inkSoft, fontSize: 14, margin: 12, formatter: (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1) },
    axisLine: { show: false },
    axisTick: { show: true, length: 6, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  }],
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 16 },
    formatter: (p) => rows[p.value[1]] + " / " + features[p.value[0]] + "<br/><b>" + p.value[2].toFixed(2) + "</b>",
  },
  visualMap: {
    hoverLink: false,
    min: -limit,
    max: limit,
    precision: 1,
    calculable: false,
    orient: "vertical",
    left: 1118,
    top: 340,
    padding: 0,
    itemHeight: 520,
    itemWidth: 22,
    inRange: { color: divRamp },
  },
  series: [{
    name: VALUE,
    type: "heatmap",
    data: cells,
    label: {
      show: true,
      fontSize: 14,
      fontWeight: 500,
      formatter: function (p) {
        const v = p.value[2];
        return v == null ? "" : v.toFixed(2);
      },
    },
    itemStyle: {
      borderColor: t.pageBg,
      borderWidth: 2,
    },
  }],
});

// Signal render-complete so the Playwright harness screenshots a settled frame.
chart.on("finished", function () { window.__anyplotReady = true; });
