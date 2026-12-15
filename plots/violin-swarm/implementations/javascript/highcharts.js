// anyplot.ai
// violin-swarm: Violin Plot with Overlaid Swarm Points
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Imprint palette: violin fill in position 1, swarm points in position 3
const violinColor = t.palette[0];
const swarmColor = t.palette[2];

// Constants
const VIOLIN_HALF_WIDTH = 0.42; // widest half-width of a violin, in category units
const GRID_SIZE = 60; // density grid points per violin
const SWARM_STEP = 0.026; // sideways spacing between neighbouring swarm points
const MARGIN = 0.04; // gap kept between swarm points and the violin outline

// Columns: set these to your data's column names
const GROUP = "Treatment group"; // role: category
const IL6 = "IL-6 concentration (pg/mL)"; // role: value

// Data: replace this block with your own records, one object per row
// IL-6 biomarker concentration across a dose-response trial; log-normal draws
// give the right-skewed shape typical of biomarker assays.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const normal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const trial = [
    { name: "Placebo", n: 45, mu: 2.3, sigma: 0.35 },
    { name: "Low Dose", n: 55, mu: 2.0, sigma: 0.3 },
    { name: "Medium Dose", n: 60, mu: 1.7, sigma: 0.28 },
    { name: "High Dose", n: 50, mu: 1.4, sigma: 0.25 },
  ];
  return trial.flatMap((g) =>
    Array.from({ length: g.n }, () => ({
      [GROUP]: g.name,
      [IL6]: Math.exp(g.mu + g.sigma * normal()),
    }))
  );
})();

// Plot: reads only data and the constants above
function stdDev(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, v) => a + (v - mean) ** 2, 0) / (values.length - 1);
  return Math.sqrt(variance);
}

// Gaussian kernel density estimate on a grid
function kernelDensity(values, gridPoints, bandwidth) {
  const norm = 1 / (values.length * bandwidth * Math.sqrt(2 * Math.PI));
  return gridPoints.map((g) => {
    let sum = 0;
    for (const v of values) {
      const u = (g - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum * norm;
  });
}

// Local half-width at an arbitrary value, by linear interpolation on the grid
function localHalfWidth(group, value) {
  const grid = group.grid;
  if (value <= grid[0]) return group.halfWidths[0];
  if (value >= grid[grid.length - 1]) return group.halfWidths[grid.length - 1];
  for (let i = 0; i < grid.length - 1; i++) {
    if (value >= grid[i] && value <= grid[i + 1]) {
      const frac = (value - grid[i]) / (grid[i + 1] - grid[i]);
      return group.halfWidths[i] + frac * (group.halfWidths[i + 1] - group.halfWidths[i]);
    }
  }
  return 0;
}

// Swarm layout: bin points by value, spread symmetrically within the locally
// available violin half-width so points stay inside the silhouette
function swarmOffsets(group) {
  const sorted = [...group.values].sort((a, b) => a - b);
  const binWidth = (group.grid[group.grid.length - 1] - group.grid[0]) / 24;
  const bins = [];
  let current = [];
  let binStart = sorted[0];
  sorted.forEach((v) => {
    if (v - binStart > binWidth && current.length > 0) {
      bins.push(current);
      current = [];
      binStart = v;
    }
    current.push(v);
  });
  if (current.length) bins.push(current);

  const points = [];
  bins.forEach((bin) => {
    const center = bin.reduce((a, b) => a + b, 0) / bin.length;
    const available = Math.max(localHalfWidth(group, center) - MARGIN, SWARM_STEP / 2);
    const rawOffsets = bin.map((_, i) => Math.ceil(i / 2) * SWARM_STEP * (i % 2 === 0 ? 1 : -1));
    const maxAbs = Math.max(...rawOffsets.map(Math.abs), SWARM_STEP / 2);
    const scale = maxAbs > available ? available / maxAbs : 1;
    bin.forEach((v, i) => points.push([v, group.index + rawOffsets[i] * scale]));
  });
  return points;
}

const categoryNames = [...new Set(data.map((d) => d[GROUP]))];
const groups = categoryNames.map((name, index) => {
  const values = data.filter((d) => d[GROUP] === name && d[IL6] != null).map((d) => d[IL6]);
  const bandwidth = 1.4 * stdDev(values) * Math.pow(values.length, -0.2);
  const pad = 1.5 * bandwidth;
  const lo = Math.min(...values) - pad;
  const hi = Math.max(...values) + pad;
  const step = (hi - lo) / (GRID_SIZE - 1);
  const grid = Array.from({ length: GRID_SIZE }, (_, i) => lo + i * step);
  const density = kernelDensity(values, grid, bandwidth);
  const maxDensity = Math.max(...density);
  const halfWidths = density.map((d) => (d / maxDensity) * VIOLIN_HALF_WIDTH);
  return {
    index,
    values,
    grid,
    halfWidths,
    rightSide: grid.map((v, i) => [v, index + halfWidths[i]]),
    leftSide: grid.map((v, i) => [v, index - halfWidths[i]]),
  };
});

const swarmData = groups.flatMap((group) => swarmOffsets(group));

// A violin is two mirrored area series that share a threshold on the axis
const violinSeries = groups.flatMap((group, index) =>
  [group.rightSide, group.leftSide].map((side, s) => ({
    type: "area",
    name: "Density estimate",
    data: side,
    threshold: index,
    color: violinColor,
    fillOpacity: 0.4,
    lineWidth: 1.5,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: index === 0 && s === 0,
  }))
);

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
    text: "violin-swarm · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    reversed: false,
    title: { text: IL6, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: GROUP, style: { color: t.inkSoft, fontSize: "16px" } },
    min: -0.5,
    max: groups.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    tickPositions: groups.map((_, i) => i),
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return categoryNames[this.value] || "";
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter() {
      if (this.series.name === "Individual trial") {
        return `${categoryNames[Math.round(this.y)]}<br/>${this.x.toFixed(1)} pg/mL`;
      }
      return false;
    },
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    ...violinSeries,
    {
      type: "scatter",
      name: "Individual trial",
      data: swarmData,
      color: swarmColor,
      marker: {
        symbol: "circle",
        radius: 3.5,
        fillColor: swarmColor,
        lineColor: t.pageBg,
        lineWidth: 0.5,
      },
      opacity: 0.85,
    },
  ],
});
