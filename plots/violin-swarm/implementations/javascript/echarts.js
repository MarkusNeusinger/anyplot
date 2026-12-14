// anyplot.ai
// violin-swarm: Violin Plot with Overlaid Swarm Points
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Deterministic seeded generator (LCG); the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const CONDITION = "Experimental Condition"; // role: category
const REACTION = "Reaction Time (ms)"; // role: value

// Data: reaction times (ms) across 4 caffeine dose conditions, one row per trial
const random = makeLcg(42);
const normal = (mean, sd) =>
  mean + sd * Math.sqrt(-2 * Math.log(random() || 1e-9)) * Math.cos(2 * Math.PI * random());
const groups = [
  ["Placebo", 55, () => normal(305, 32)],
  // bimodal: a subset of subjects respond strongly to the low dose
  ["Low Dose", 60, (i) => (i % 3 === 0 ? normal(310, 16) : normal(245, 18))],
  ["Medium Dose", 48, () => normal(262, 28)],
  ["High Dose", 65, () => normal(248, 24)],
];
const data = groups.flatMap(([name, n, draw]) =>
  Array.from({ length: n }, (_, i) => ({ [CONDITION]: name, [REACTION]: draw(i) }))
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CONDITION]))];

// Kernel density estimate (Gaussian kernel, Silverman bandwidth)
function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  return sorted[base + 1] !== undefined
    ? sorted[base] + (pos - base) * (sorted[base + 1] - sorted[base])
    : sorted[base];
}
function silvermanBandwidth(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((s, v) => s + v, 0) / values.length;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - mean) ** 2, 0) / values.length);
  const spread = Math.min(sd, (quantile(sorted, 0.75) - quantile(sorted, 0.25)) / 1.34);
  return 0.9 * (spread || sd || 1) * Math.pow(values.length, -0.2);
}

const GRID_POINTS = 80;
const MAX_HALF_WIDTH = 0.38;

// One density profile per category, normalised to a common maximum half-width
const violins = categories.map((category, index) => {
  const values = data
    .filter((d) => d[CONDITION] === category && d[REACTION] != null)
    .map((d) => d[REACTION]);
  const bandwidth = silvermanBandwidth(values);
  const lo = Math.min(...values) - 2.5 * bandwidth;
  const hi = Math.max(...values) + 2.5 * bandwidth;
  const grid = Array.from({ length: GRID_POINTS }, (_, i) => lo + (i / (GRID_POINTS - 1)) * (hi - lo));
  const densities = grid.map((y) => values.reduce((s, v) => s + Math.exp(-0.5 * ((y - v) / bandwidth) ** 2), 0));
  const maxDensity = Math.max(...densities);
  const halfWidths = densities.map((d) => (d / maxDensity) * MAX_HALF_WIDTH);
  // number of distinct density peaks (above 20 % of the maximum) flags a multimodal group
  const peaks = densities.filter(
    (d, i) => i > 0 && i < GRID_POINTS - 1 && d > densities[i - 1] && d >= densities[i + 1] && d > 0.2 * maxDensity
  ).length;
  return { category, index, values, grid, halfWidths, peaks };
});

const yLo = Math.floor(Math.min(...violins.map((v) => v.grid[0])) / 25) * 25;
const yHi = Math.ceil(Math.max(...violins.map((v) => v.grid[GRID_POINTS - 1])) / 25) * 25;
const X_PAD = 0.65;
const xLo = -X_PAD;
const xHi = categories.length - 1 + X_PAD;

const chart = echarts.init(document.getElementById("container"));
const GRID_BOX = { left: 100, right: 60, top: 130, bottom: 90 };
const pxPerX = (chart.getWidth() - GRID_BOX.left - GRID_BOX.right) / (xHi - xLo);
const pxPerY = (chart.getHeight() - GRID_BOX.top - GRID_BOX.bottom) / (yHi - yLo);

// Beeswarm: each point keeps its value; only its sideways offset is searched,
// the smallest one that leaves a full marker diameter to every placed neighbour
const POINT_SIZE = 9;
function beeswarmOffsets(values) {
  const placed = [];
  const offsets = new Array(values.length).fill(0);
  values
    .map((_, i) => i)
    .sort((a, b) => values[a] - values[b])
    .forEach((i) => {
      const py = values[i] * pxPerY;
      for (let step = 0; ; step++) {
        const candidates = step === 0 ? [0] : [step * 0.5 * POINT_SIZE, -step * 0.5 * POINT_SIZE];
        const free = candidates.find((px) =>
          placed.every((p) => Math.hypot(p.px - px, p.py - py) >= POINT_SIZE + 1)
        );
        if (free !== undefined) {
          placed.push({ px: free, py });
          offsets[i] = free / pxPerX;
          return;
        }
      }
    });
  return offsets;
}

const violinOutlines = violins.map((violin) => [
  ...violin.grid.map((y, i) => [violin.index + violin.halfWidths[i], y]),
  ...violin.grid.map((y, i) => [violin.index - violin.halfWidths[i], y]).reverse(),
]);

const swarmPoints = violins.flatMap((violin) => {
  const offsets = beeswarmOffsets(violin.values);
  return violin.values.map((value, i) => [violin.index + offsets[i], value]);
});

function hexToRgba(hex, alpha) {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Accent the one clearly multimodal group, if the data has one
const mostPeaks = Math.max(...violins.map((v) => v.peaks));
const bimodalIndex = mostPeaks >= 2 ? violins.findIndex((v) => v.peaks === mostPeaks) : -1;

function renderViolin(params, api) {
  const accent = params.dataIndex === bimodalIndex;
  return {
    type: "polygon",
    shape: { points: violinOutlines[params.dataIndex].map((p) => api.coord(p)) },
    style: {
      fill: hexToRgba(t.palette[0], 0.4),
      stroke: accent ? t.amber : t.palette[0],
      lineWidth: accent ? 2.5 : 1.5,
    },
  };
}

const titleText = "Reaction Time by Caffeine Dose · violin-swarm · javascript · echarts · anyplot.ai";
const titleFontSize =
  titleText.length > 110 ? Math.max(16, Math.round(24 * (110 / titleText.length))) : titleText.length > 67 ? 24 : 22;

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: titleText,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    top: 60,
    left: "center",
    itemWidth: 18,
    itemHeight: 12,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    data: ["Density", "Observations"],
  },
  grid: GRID_BOX,
  xAxis: {
    type: "value",
    min: xLo,
    max: xHi,
    axisLabel: {
      customValues: categories.map((_, i) => i),
      formatter: (val) => categories[val],
      color: t.inkSoft,
      fontSize: 16,
    },
    axisTick: { customValues: categories.map((_, i) => i) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
    name: CONDITION,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
  },
  yAxis: {
    type: "value",
    min: yLo,
    max: yHi,
    name: REACTION,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Density",
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: renderViolin,
      data: categories.map((_, i) => i),
      itemStyle: { color: hexToRgba(t.palette[0], 0.6) },
      clip: true,
      silent: true,
      z: 2,
    },
    {
      name: "Observations",
      type: "scatter",
      data: swarmPoints,
      symbolSize: POINT_SIZE,
      itemStyle: { color: t.palette[1], borderColor: t.pageBg, borderWidth: 1, opacity: 0.9 },
      z: 3,
    },
  ],
});

// Callout above the multimodal group
if (bimodalIndex >= 0) {
  const top = violins[bimodalIndex].grid[GRID_POINTS - 1];
  const [labelX, labelY] = chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [bimodalIndex, top]);
  chart.setOption({
    graphic: [
      {
        type: "text",
        left: labelX - 76,
        top: labelY - 28,
        z: 10,
        style: { text: "Bimodal response", fill: t.amber, fontSize: 14, fontWeight: 600 },
      },
    ],
  });
}
