// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const VARIABLES = ["Sleep Hours", "Resting HR", "Daily Steps", "VO2 Max", "Body Fat %", "Stress Score", "Hydration"]; // role: variable_

// Data: replace this block with your own records, one object per row (one observation each)
// Observations of wellness-tracking metrics from a fitness cohort, drawn from a seeded
// generator and mixed through a fixed lower-triangular factor so the metrics correlate.
const makeLcg = (seed) => {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
};
const rand = makeLcg(42);
const gauss = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const mixing = [
  [1, 0, 0, 0, 0, 0, 0],
  [-0.42, 0.908, 0, 0, 0, 0, 0],
  [0.18, -0.28, 0.943, 0, 0, 0, 0],
  [0.35, -0.62, 0.364, 0.6, 0, 0, 0],
  [-0.28, 0.366, -0.357, -0.341, 0.737, 0, 0],
  [-0.61, 0.147, -0.094, 0.065, 0.046, 0.769, 0],
  [0.22, -0.063, 0.268, -0.04, -0.045, -0.347, 0.867],
];
const data = Array.from({ length: 300 }, () => {
  const z = VARIABLES.map(() => gauss());
  return Object.fromEntries(VARIABLES.map((name, i) => [name, mixing[i].reduce((acc, w, k) => acc + w * z[k], 0)]));
});

// Plot: reads only data and the constants above
// Pairwise Pearson correlations of the variable columns.
const columns = VARIABLES.map((name) => data.map((d) => d[name]));
const means = columns.map((c) => c.reduce((a, b) => a + b, 0) / c.length);
const pearson = (i, j) => {
  let sxy = 0;
  let sxx = 0;
  let syy = 0;
  columns[i].forEach((x, r) => {
    const dx = x - means[i];
    const dy = columns[j][r] - means[j];
    sxy += dx * dy;
    sxx += dx * dx;
    syy += dy * dy;
  });
  return sxy / Math.sqrt(sxx * syy);
};

// Diverging ramp: the fields stops sampled at 256 even steps (visualMap takes even colors only)
const hexChannel = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return [0, 1, 2].map((k) => Math.round(hexChannel(c0, k) + (hexChannel(c1, k) - hexChannel(c0, k)) * f));
};
const toHex = (rgb) => "#" + rgb.map((v) => v.toString(16).padStart(2, "0")).join("");
const divRamp = Array.from({ length: 256 }, (_, k) => toHex(rampAt(t.divFields, k / 255)));

// Per-cell label color: whichever ink anchor wins more WCAG contrast against the cell's fill
const relLuminance = ([r, g, b]) => {
  const chan = (v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b);
};
const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
const DARK_TEXT = "#1A1A17";
const LIGHT_TEXT = "#F0EFE8";
const labelColorFor = (value) => {
  const cellLum = relLuminance(rampAt(t.divFields, (value + 1) / 2));
  return contrast(cellLum, relLuminance([26, 26, 23])) >= contrast(cellLum, relLuminance([240, 239, 232]))
    ? DARK_TEXT
    : LIGHT_TEXT;
};

// Lower triangle only; the diagonal (always 1.00) is muted and unlabeled so the
// off-diagonal correlations carry the focus.
const heatmapData = [];
VARIABLES.forEach((_, row) => {
  for (let col = 0; col <= row; col++) {
    const isDiagonal = col === row;
    const value = isDiagonal ? 1 : pearson(row, col);
    heatmapData.push({
      value: [col, row, value],
      label: isDiagonal ? { show: false } : { color: labelColorFor(value) },
      itemStyle: isDiagonal ? { opacity: 0.4 } : {},
    });
  }
});

const chart = echarts.init(document.getElementById("container"));

const title = "heatmap-correlation · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  // Equal width and height keep the cells square
  grid: { left: 170, top: 100, width: 880, height: 880 },
  xAxis: {
    type: "category",
    data: VARIABLES,
    splitArea: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 15, rotate: 40 },
  },
  yAxis: {
    type: "category",
    data: VARIABLES,
    inverse: true,
    splitArea: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
  },
  // Sits in the blank upper-right wedge the triangle mask leaves behind
  visualMap: {
    type: "continuous",
    min: -1,
    max: 1,
    calculable: false,
    orient: "vertical",
    right: 150,
    top: 130,
    itemHeight: 600,
    itemWidth: 24,
    inRange: { color: divRamp },
    text: ["1.0", "-1.0"],
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  // Midpoint of the fixed -1..1 range, level with the middle of the color bar
  graphic: [
    {
      type: "text",
      left: 1042,
      top: 459,
      style: { text: "0", fill: t.inkSoft, fontSize: 15 },
    },
  ],
  series: [
    {
      type: "heatmap",
      data: heatmapData,
      itemStyle: { borderColor: t.pageBg, borderWidth: 4 },
      label: {
        show: true,
        fontSize: 15,
        fontWeight: 600,
        formatter: (params) => params.value[2].toFixed(2),
      },
    },
  ],
});
