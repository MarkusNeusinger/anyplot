// anyplot.ai
// violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task Type"; // role: category
const LEVEL = "Expertise Level"; // role: group
const RT = "Reaction Time (ms)"; // role: value

// Layout constants (spacing between categories and between the two violins of a category)
const categorySpacing = 3.4;
const groupOffset = 0.85;
const maxViolinHalfWidth = 0.62;
const maxSwarmHalfWidth = 0.55;
const kdeGridSize = 46;

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

// Kernel density estimate (Gaussian, Silverman bandwidth), peak-normalised
function kde(values, gridSize) {
  const n = values.length;
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const std = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / n);
  const bandwidth = 1.06 * std * Math.pow(n, -0.2);
  const lo = Math.min(...values) - 1.4 * bandwidth;
  const hi = Math.max(...values) + 1.4 * bandwidth;
  const grid = Array.from({ length: gridSize }, (_, i) => lo + ((hi - lo) * i) / (gridSize - 1));
  const raw = grid.map((v) => values.reduce((acc, xi) => acc + Math.exp(-0.5 * ((v - xi) / bandwidth) ** 2), 0));
  const peak = Math.max(...raw);
  return { grid, density: raw.map((d) => d / peak) };
}

// Beeswarm-style dodge: spread same-bin trials sideways
function beeswarmOffsets(values, maxHalfWidth, binCount) {
  const lo = Math.min(...values);
  const binWidth = (Math.max(...values) - lo) / binCount || 1;
  const bins = Array.from({ length: binCount }, () => []);
  values.forEach((v, i) => bins[Math.min(binCount - 1, Math.floor((v - lo) / binWidth))].push(i));
  const offsets = new Array(values.length).fill(0);
  bins.forEach((idxs) => {
    const n = idxs.length;
    if (n <= 1) return;
    const spacing = Math.min(0.11, (2 * maxHalfWidth) / n);
    idxs.forEach((i, k) => {
      offsets[i] = (k - (n - 1) / 2) * spacing;
    });
  });
  return offsets;
}

// Data: reaction-time trial, 3 cognitive tasks x 2 expertise levels, 40 trials each
const rand = makeLcg(42);
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
const difficultyFactor = [1, 1.18, 1.35];
const data = ["Visual Search", "Pattern Matching", "Sequence Recall"].flatMap((task, ci) =>
  ["Novice", "Expert"].flatMap((level) => {
    const mean = (level === "Novice" ? 680 : 410) * difficultyFactor[ci];
    const std = (level === "Novice" ? 140 : 75) * difficultyFactor[ci];
    return Array.from({ length: 40 }, () => ({ [TASK]: task, [LEVEL]: level, [RT]: randNormal(mean, std) }));
  }),
);

// Plot: the value axis (series x) renders vertically because the chart is inverted;
// each violin is two mirrored `area` series filled from the group's center line
// (`threshold`) out to its KDE curve, since only the core bundle is loaded.
const categories = [...new Set(data.map((d) => d[TASK]))];
const groups = [...new Set(data.map((d) => d[LEVEL]))];
const categoryCenters = categories.map((_, i) => i * categorySpacing);
const groupSlot = (gi) => (gi - (groups.length - 1) / 2) * 2 * groupOffset;
const series = [];

categories.forEach((category, ci) => {
  groups.forEach((group, gi) => {
    const values = data.filter((d) => d[TASK] === category && d[LEVEL] === group).map((d) => d[RT]);
    const center = categoryCenters[ci] + groupSlot(gi);
    const color = t.palette[gi];
    const { grid, density } = kde(values, kdeGridSize);
    const violinSide = (sign, showInLegend) => ({
      type: "area",
      name: group,
      data: grid.map((v, i) => [v, center + sign * density[i] * maxViolinHalfWidth]),
      threshold: center,
      color,
      fillOpacity: 0.45,
      lineWidth: 1.5,
      lineColor: color,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend,
    });
    series.push(violinSide(1, ci === 0), violinSide(-1, false));

    const offsets = beeswarmOffsets(values, maxSwarmHalfWidth, 14);
    series.push({
      type: "scatter",
      name: `${category} · ${group} trials`,
      data: values.map((v, i) => [v, center + offsets[i]]),
      marker: { symbol: "circle", radius: 3, fillColor: Highcharts.color(color).setOpacity(0.8).get(), lineWidth: 0 },
      showInLegend: false,
      tooltip: { pointFormat: `${category} · ${group}<br/>${RT}: {point.x:.0f}` },
    });
  });
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "violin-grouped-swarm · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: RT, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: TASK, style: { color: t.inkSoft, fontSize: "16px" } },
    min: -0.62 * categorySpacing,
    max: categoryCenters[categoryCenters.length - 1] + 0.65 * categorySpacing,
    startOnTick: false,
    endOnTick: false,
    tickPositions: categoryCenters,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return categories[categoryCenters.indexOf(this.value)] ?? "";
      },
    },
  },
  legend: {
    title: { text: LEVEL, style: { color: t.inkSoft, fontSize: "14px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 2,
  },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink } },
  plotOptions: { series: { animation: false } },
  series,
});
