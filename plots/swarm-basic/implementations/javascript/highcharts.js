// anyplot.ai
// swarm-basic: Basic Swarm Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator (mulberry32) so the sample is the same on every render
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const GROUP = "Treatment Group"; // role: category
const CRP = "CRP Level (mg/L)"; // role: value

// Data: replace this block with your own records, one object per row
const rand = mulberry32(42);
const specs = [
  { name: "Placebo", mean: 8.2, sd: 2.4, n: 42 },
  { name: "Low Dose", mean: 6.5, sd: 2.1, n: 40 },
  { name: "Med Dose", mean: 4.8, sd: 1.9, n: 40 },
  { name: "High Dose", mean: 3.1, sd: 1.6, n: 38 },
];
const data = specs.flatMap((s) =>
  Array.from({ length: s.n }, () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return { [GROUP]: s.name, [CRP]: Math.max(0.2, s.mean + z * s.sd) };
  }),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[GROUP]))];
const groups = categories.map((name) => {
  const values = data.filter((d) => d[GROUP] === name).map((d) => d[CRP]).filter((v) => v != null);
  return { name, values, sampleMean: values.reduce((a, b) => a + b, 0) / values.length };
});

// Beeswarm layout: bin points by value, fan them out from center-out.
// Also reports the densest bin size so denser groups can render more
// transparent, easing within-bin overlap where points stack up the most.
function beeswarmOffsets(values, binWidth, gap) {
  const order = values.map((v, i) => i).sort((a, b) => values[a] - values[b]);
  const offsets = new Array(values.length).fill(0);
  let bin = [];
  let binStart = null;
  let maxBinSize = 0;

  const flushBin = () => {
    maxBinSize = Math.max(maxBinSize, bin.length);
    bin.forEach((idx, k) => {
      const side = k % 2 === 0 ? 1 : -1;
      const rank = Math.ceil((k + 1) / 2);
      offsets[idx] = side * rank * gap;
    });
    bin = [];
  };

  order.forEach((i) => {
    const v = values[i];
    if (binStart === null || v - binStart > binWidth) {
      flushBin();
      binStart = v;
    }
    bin.push(i);
  });
  flushBin();

  return { offsets, maxBinSize };
}

const BIN_WIDTH = 0.5; // mg/L — points within this range share a swarm bin
const SWARM_GAP = 0.045; // category-axis units between adjacent swarm points

groups.forEach((g, i) => {
  const { offsets, maxBinSize } = beeswarmOffsets(g.values, BIN_WIDTH, SWARM_GAP);
  g.points = g.values.map((v, k) => ({ x: i + offsets[k], y: Number(v.toFixed(2)) }));
  g.maxBinSize = maxBinSize;
  g.swarmEdge = i + Math.max(...offsets.map(Math.abs));
});

// Denser groups (bigger densest-bin stacks) render more transparent so
// overlapping points stay individually readable; sparser groups stay opaque.
const densestBin = Math.max(...groups.map((g) => g.maxBinSize));
const sparsestBin = Math.min(...groups.map((g) => g.maxBinSize));
const binRange = densestBin - sparsestBin || 1;
groups.forEach((g) => {
  const density = (g.maxBinSize - sparsestBin) / binRange;
  g.opacity = 0.88 - density * 0.28; // 0.88 (sparsest) down to 0.60 (densest)
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "swarm-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories,
    min: -0.6,
    max: categories.length - 1 + 0.6,
    tickPositions: categories.map((_, i) => i),
    lineWidth: 0,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: GROUP, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: { text: CRP, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { marker: { symbol: "circle", radius: 5, lineWidth: 0 } },
  },
  series: [
    ...groups.map((g, i) => ({
      name: g.name,
      type: "scatter",
      color: t.palette[i],
      data: g.points,
      opacity: g.opacity,
      showInLegend: false,
    })),
    {
      name: "Group mean",
      type: "scatter",
      color: t.ink,
      zIndex: 5,
      data: groups.map((g, i) => ({ x: i, y: Number(g.sampleMean.toFixed(2)) })),
      marker: { symbol: "diamond", radius: 9, lineColor: t.pageBg, lineWidth: 3 },
      showInLegend: true,
    },
    {
      // Mean values sit beside each swarm, clear of every marker
      name: "Mean value",
      type: "scatter",
      zIndex: 6,
      enableMouseTracking: false,
      showInLegend: false,
      marker: { enabled: false },
      data: groups.map((g, i) => ({
        x: g.swarmEdge + 0.06,
        y: Number(g.sampleMean.toFixed(2)),
        dataLabels: {
          enabled: true,
          align: "left",
          verticalAlign: "middle",
          format: "mean " + g.sampleMean.toFixed(1),
          style: {
            color: t.ink,
            fontSize: "14px",
            fontWeight: "600",
            textOutline: "2px " + t.pageBg,
          },
        },
      })),
    },
  ],
});
