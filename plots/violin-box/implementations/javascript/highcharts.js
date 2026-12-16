// anyplot.ai
// violin-box: Violin Plot with Embedded Box Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const METHOD = "Study method"; // role: group
const SCORE = "Exam Score (0–100)"; // role: value

// Data: replace this block with your own records, one object per row
// Exam scores under 3 study methods. Self-Study is a mix of students who
// never got going and students who thrived alone — a bimodal distribution
// that a violin plot reveals but a bare box plot would hide.
// Tiny LCG PRNG + Box-Muller — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
function randNormal() {
  let u1 = 0;
  while (u1 === 0) u1 = rand();
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const mixture = [
  ["Self-Study", [[60, 58, 7], [60, 82, 6]]],
  ["Group Study", [[120, 72, 9]]],
  ["Tutored", [[120, 84, 5]]],
];
const data = mixture.flatMap(([method, parts]) =>
  parts.flatMap(([n, mean, std]) =>
    Array.from({ length: n }, () => ({
      [METHOD]: method,
      [SCORE]: Math.min(100, Math.max(0, mean + std * randNormal())),
    })),
  ),
);

// Plot: reads only data and the constants above
function quantile(sortedArr, q) {
  const pos = (sortedArr.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sortedArr[base + 1] !== undefined
    ? sortedArr[base] + rest * (sortedArr[base + 1] - sortedArr[base])
    : sortedArr[base];
}
function boxStats(sorted) {
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const inFence = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
  return {
    q1,
    median,
    q3,
    whiskerMin: inFence[0],
    whiskerMax: inFence[inFence.length - 1],
    outliers: sorted.filter((v) => !inFence.includes(v)),
  };
}
function gaussianKde(samples, bandwidth, grid) {
  const n = samples.length;
  return grid.map((x) => {
    let sum = 0;
    for (let j = 0; j < n; j++) {
      const u = (x - samples[j]) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum / (n * bandwidth * Math.sqrt(2 * Math.PI));
  });
}

const methods = [...new Set(data.map((d) => d[METHOD]))];
const halfWidthMax = 0.38; // violin half-height, in category-row units
const halfBoxHeight = 0.14; // box half-height, centered inside the violin
const capHalf = 0.09; // whisker end-cap half-height
const chipOffset = 0.5; // stat chip sits midway between two violin rows
const gridN = 161;

const groups = methods.map((method, i) => {
  const samples = data
    .filter((d) => d[METHOD] === method && d[SCORE] != null)
    .map((d) => d[SCORE]);
  const sorted = [...samples].sort((a, b) => a - b);
  const n = sorted.length;
  const mean = sorted.reduce((a, b) => a + b, 0) / n;
  const std = Math.sqrt(sorted.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
  const iqr = quantile(sorted, 0.75) - quantile(sorted, 0.25);
  const bandwidth = 0.9 * Math.min(std, iqr / 1.34) * Math.pow(n, -0.2);
  // Each violin ends two bandwidths past its own data range, not on a shared grid.
  const lo = Math.max(0, sorted[0] - 2 * bandwidth);
  const hi = Math.min(100, sorted[n - 1] + 2 * bandwidth);
  const grid = Array.from({ length: gridN }, (_, j) => lo + ((hi - lo) * j) / (gridN - 1));
  const density = gaussianKde(sorted, bandwidth, grid);
  const maxDensity = Math.max(...density);
  return {
    method,
    baseline: i,
    color: t.palette[i],
    grid,
    halfWidth: density.map((v) => (v / maxDensity) * halfWidthMax),
    stats: boxStats(sorted),
  };
});

const series = groups.flatMap((g) => {
  const { baseline, color, grid, halfWidth, stats: st } = g;
  const fill = Highcharts.color(color).setOpacity(0.32).get("rgba");
  const last = grid.length - 1;
  // Closed silhouette: start and end on the row's axis, in between the KDE curve.
  const upperCurve = [
    [grid[0], baseline],
    ...grid.map((x, j) => [x, baseline + halfWidth[j]]),
    [grid[last], baseline],
  ];
  const lowerCurve = [
    [grid[0], baseline],
    ...grid.map((x, j) => [x, baseline - halfWidth[j]]),
    [grid[last], baseline],
  ];
  const gapX = (st.q1 + st.q3) / 2;
  const base = { marker: { enabled: false }, enableMouseTracking: false, showInLegend: false };

  return [
    {
      ...base,
      id: `violin-${baseline}`,
      name: g.method,
      type: "area",
      data: upperCurve,
      threshold: baseline,
      color,
      fillColor: fill,
      lineWidth: 2,
    },
    {
      ...base,
      linkedTo: `violin-${baseline}`,
      type: "area",
      data: lowerCurve,
      threshold: baseline,
      color,
      fillColor: fill,
      lineWidth: 2,
    },
    // Box: a floating rectangle (2-point area with an offset threshold).
    {
      ...base,
      type: "area",
      data: [
        [st.q1, baseline + halfBoxHeight],
        [st.q3, baseline + halfBoxHeight],
      ],
      threshold: baseline - halfBoxHeight,
      color: t.ink,
      fillColor: Highcharts.color(t.ink).setOpacity(0.82).get("rgba"),
      lineWidth: 1.5,
    },
    // Whiskers, with a null gap over the box.
    {
      ...base,
      type: "line",
      data: [
        [st.whiskerMin, baseline],
        [st.q1, baseline],
        [gapX, null],
        [st.q3, baseline],
        [st.whiskerMax, baseline],
      ],
      color: t.inkSoft,
      lineWidth: 1.5,
    },
    // Whisker caps.
    {
      ...base,
      type: "line",
      data: [
        [st.whiskerMin, baseline - capHalf],
        [st.whiskerMin, baseline + capHalf],
        [gapX, null],
        [st.whiskerMax, baseline - capHalf],
        [st.whiskerMax, baseline + capHalf],
      ],
      color: t.inkSoft,
      lineWidth: 1.5,
    },
    // Median notch.
    {
      ...base,
      type: "line",
      data: [
        [st.median, baseline - halfBoxHeight],
        [st.median, baseline + halfBoxHeight],
      ],
      color: t.pageBg,
      lineWidth: 3,
    },
    ...(st.outliers.length
      ? [
          {
            type: "scatter",
            data: st.outliers.map((v) => [v, baseline]),
            color,
            marker: {
              symbol: "circle",
              radius: 5,
              fillColor: color,
              lineColor: t.pageBg,
              lineWidth: 1,
            },
            showInLegend: false,
            tooltip: { pointFormat: `${g.method} outlier: <b>{point.x:.1f}</b>` },
          },
        ]
      : []),
    // Stat chip: a dataLabel badge with the box's Q1/median/Q3, set in the gap
    // above the violin so it never touches the outline.
    {
      ...base,
      type: "scatter",
      data: [
        {
          x: st.median,
          y: baseline - chipOffset,
          custom: { q1: st.q1, median: st.median, q3: st.q3 },
        },
      ],
      dataLabels: {
        enabled: true,
        align: "center",
        verticalAlign: "middle",
        y: 0,
        format: "Q1 {point.custom.q1:.0f} · Med {point.custom.median:.0f} · Q3 {point.custom.q3:.0f}",
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        borderWidth: 1,
        borderRadius: 4,
        padding: 4,
        style: {
          color: t.inkSoft,
          fontSize: "13px",
          fontWeight: "500",
          textOutline: "none",
        },
      },
    },
  ];
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "violin-box · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Self-Study is bimodal — disengaged and independently-thriving students form two distinct peaks",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "linear",
    min: Math.min(...groups.map((g) => g.grid[0])),
    max: Math.max(...groups.map((g) => g.grid[g.grid.length - 1])),
    startOnTick: false,
    endOnTick: false,
    title: { text: SCORE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    type: "linear",
    min: -0.6,
    max: methods.length - 1 + 0.6,
    minPadding: 0,
    maxPadding: 0,
    startOnTick: false,
    endOnTick: false,
    tickPositions: methods.map((_, i) => i),
    reversed: true,
    title: { text: null },
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      formatter() {
        return methods[this.value];
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
  },
  legend: { enabled: false },
  tooltip: { enabled: true },
  plotOptions: { series: { animation: false } },
  series,
});
