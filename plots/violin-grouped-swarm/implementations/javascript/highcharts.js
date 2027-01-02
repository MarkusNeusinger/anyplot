// anyplot.ai
// violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task Type"; // role: category
const LEVEL = "Expertise Level"; // role: group
const REACTION = "Reaction Time (ms)"; // role: value

// Constants
const categorySpacing = 3.4;
const groupOffset = 0.85;
const maxViolinHalfWidth = 0.62;
const maxSwarmHalfWidth = 0.55;
const kdeGridSize = 46;
const swarmBins = 14;

// Seeded generator: the browser has no seeded RNG
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Data: replace this block with your own records, one object per row
// Reaction-time trial: 3 cognitive tasks x 2 expertise levels, 40 trials each.
const data = ["Visual Search", "Pattern Matching", "Sequence Recall"].flatMap(
  (task, ti) =>
    ["Novice", "Expert"].flatMap((level) => {
      const factor = [1, 1.18, 1.35][ti];
      const mean = (level === "Novice" ? 680 : 410) * factor;
      const std = (level === "Novice" ? 140 : 75) * factor;
      return Array.from({ length: 40 }, () => {
        const u1 = Math.max(lcg(), 1e-9);
        const u2 = lcg();
        const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
        return { [TASK]: task, [LEVEL]: level, [REACTION]: mean + z * std };
      });
    }),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[TASK]))];
const groups = [...new Set(data.map((d) => d[LEVEL]))];
const categoryCenters = categories.map((_, i) => i * categorySpacing);
const centerToCategory = {};
categoryCenters.forEach((center, i) => {
  centerToCategory[center] = categories[i];
});

// Gaussian kernel density estimate, Silverman bandwidth, scaled to peak 1
function kde(values, gridSize) {
  const n = values.length;
  const mean = values.reduce((a, b) => a + b, 0) / n;
  const std = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / n);
  const bandwidth = 1.06 * std * Math.pow(n, -0.2);
  const min = Math.min(...values) - 1.4 * bandwidth;
  const max = Math.max(...values) + 1.4 * bandwidth;
  const grid = Array.from(
    { length: gridSize },
    (_, i) => min + ((max - min) * i) / (gridSize - 1),
  );
  const raw = grid.map((v) =>
    values.reduce(
      (acc, xi) => acc + Math.exp(-0.5 * ((v - xi) / bandwidth) ** 2),
      0,
    ),
  );
  const peak = Math.max(...raw);
  return { grid, density: raw.map((d) => d / peak) };
}

// Beeswarm-style dodge: spread same-bin trials sideways
function beeswarmOffsets(values, maxHalfWidth, binCount) {
  const min = Math.min(...values);
  const binWidth = (Math.max(...values) - min) / binCount || 1;
  const bins = Array.from({ length: binCount }, () => []);
  values.forEach((v, i) => {
    bins[Math.min(binCount - 1, Math.floor((v - min) / binWidth))].push(i);
  });
  const offsets = new Array(values.length).fill(0);
  bins.forEach((idxs) => {
    const n = idxs.length;
    const spacing = Math.min(0.11, (2 * maxHalfWidth) / n);
    idxs.forEach((i, k) => {
      offsets[i] = (k - (n - 1) / 2) * spacing;
    });
  });
  return offsets;
}

const series = [];
categories.forEach((category, ci) => {
  groups.forEach((group, gi) => {
    const values = data
      .filter((d) => d[TASK] === category && d[LEVEL] === group)
      .map((d) => d[REACTION]);
    const center = categoryCenters[ci] + (gi === 0 ? -groupOffset : groupOffset);
    const color = t.palette[gi];
    const { grid, density } = kde(values, kdeGridSize);
    // Two mirrored area series per violin, filled from the group's center line
    // The first series of each group owns the legend entry; every other series
    // of that group links to it, so one legend click toggles the whole group
    const legendId = `group-${gi}`;
    const isOwner = (si) => ci === 0 && si === 0;
    [1, -1].forEach((side, si) => {
      series.push({
        type: "area",
        name: group,
        ...(isOwner(si) ? { id: legendId } : { linkedTo: legendId }),
        data: grid.map((v, i) => [v, center + side * density[i] * maxViolinHalfWidth]),
        threshold: center,
        color,
        fillOpacity: 0.45,
        lineWidth: 1.5,
        lineColor: color,
        marker: { enabled: false },
        enableMouseTracking: false,
        showInLegend: ci === 0 && si === 0,
      });
    });

    const offsets = beeswarmOffsets(values, maxSwarmHalfWidth, swarmBins);
    series.push({
      type: "scatter",
      name: `${category} · ${group} trials`,
      linkedTo: legendId,
      data: values.map((v, i) => [v, center + offsets[i]]),
      marker: {
        symbol: "circle",
        radius: 3,
        fillColor: Highcharts.color(color).setOpacity(0.8).get(),
        lineWidth: 0,
      },
      showInLegend: false,
      tooltip: {
        pointFormat: `${category} · ${group}<br/>${REACTION}: {point.x:.0f}`,
      },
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
  // The series' x is the value axis; it renders vertically, ascending upward
  xAxis: {
    reversed: false,
    title: { text: REACTION, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: TASK, style: { color: t.inkSoft, fontSize: "16px" } },
    min: categoryCenters[0] - groupOffset - maxViolinHalfWidth - 0.65,
    max: categoryCenters[categoryCenters.length - 1] + 2.2,
    startOnTick: false,
    endOnTick: false,
    tickPositions: categoryCenters,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return centerToCategory[this.value] || "";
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
