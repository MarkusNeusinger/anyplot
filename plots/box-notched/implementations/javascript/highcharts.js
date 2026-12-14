// anyplot.ai
// box-notched: Notched Box Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const BATCH = "Manufacturing Batch"; // role: category
const LIFESPAN = "Bulb Lifespan (hours)"; // role: value

// Data: replace this block with your own records, one object per row
const names = ["Batch A", "Batch B", "Batch C", "Batch D", "Batch E"];
const means = [1180, 1155, 1240, 1150, 1205];
const stds = [55, 60, 50, 65, 58];
const sizes = [50, 32, 60, 28, 45];
// An early failure and a long-lived unit join some batches as outliers
const extras = { 0: [1430], 2: [1015], 3: [980, 1395] };

let state = 42;
const rand = () => {
  state = (state * 1664525 + 1013904223) >>> 0;
  return state / 4294967296;
};
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};

const data = names.flatMap((name, i) => [
  ...Array.from({ length: sizes[i] }, () => ({ [BATCH]: name, [LIFESPAN]: Math.round(randNormal(means[i], stds[i])) })),
  ...(extras[i] || []).map((v) => ({ [BATCH]: name, [LIFESPAN]: v })),
]);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[BATCH]))];

const quantile = (sorted, q) => {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const next = sorted[base + 1] ?? sorted[base];
  return sorted[base] + (pos - base) * (next - sorted[base]);
};

const stats = categories.map((name) => {
  const sorted = data
    .filter((d) => d[BATCH] === name && d[LIFESPAN] != null)
    .map((d) => d[LIFESPAN])
    .sort((a, b) => a - b);
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const inside = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
  const notch = (1.57 * iqr) / Math.sqrt(sorted.length);
  return {
    q1,
    median,
    q3,
    low: inside[0],
    high: inside[inside.length - 1],
    outliers: sorted.filter((v) => !inside.includes(v)),
    notchLow: median - notch,
    notchHigh: median + notch,
  };
});

// The pair with the widest gap between non-overlapping notches is the clearest
// "significantly different medians" call-out.
let pair = null;
stats.forEach((a, i) => {
  stats.slice(i + 1).forEach((b, k) => {
    const gap = Math.max(b.notchLow - a.notchHigh, a.notchLow - b.notchHigh);
    if (gap > 0 && (!pair || gap > pair.gap)) pair = { i, j: i + 1 + k, gap };
  });
});

const values = data.map((d) => d[LIFESPAN]).filter((v) => v != null);
const span = Math.max(...values) - Math.min(...values);
const bracketY = pair ? Math.max(stats[pair.i].high, stats[pair.j].high) + span * 0.07 : null;
const yMin = Math.min(...values) - span * 0.05;
const yMax = Math.max(...values, bracketY ?? -Infinity) + span * (pair ? 0.1 : 0.05);

const HALF = 0.25; // box half width, in category slots
const WAIST = 0.1; // half width at the median, the notch's deepest point
const CAP = 0.1; // whisker cap half width

const boxSeries = stats.map((s, i) => ({
  type: "line",
  name: categories[i],
  color: t.palette[i % t.palette.length],
  lineWidth: 2.5,
  marker: { enabled: false },
  enableMouseTracking: false,
  data: [
    // Box outline: Q3 edge, right side pinched in to the median, Q1 edge, left side
    [i - HALF, s.q3], [i + HALF, s.q3], [i + HALF, s.notchHigh], [i + WAIST, s.median],
    [i + HALF, s.notchLow], [i + HALF, s.q1], [i - HALF, s.q1], [i - HALF, s.notchLow],
    [i - WAIST, s.median], [i - HALF, s.notchHigh], [i - HALF, s.q3],
    null,
    // Whiskers with caps
    [i, s.q3], [i, s.high], null, [i - CAP, s.high], [i + CAP, s.high], null,
    [i, s.q1], [i, s.low], null, [i - CAP, s.low], [i + CAP, s.low],
  ],
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "box-notched · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Non-overlapping notches indicate significantly different medians (95% CI)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -0.5,
    max: categories.length - 0.5,
    tickPositions: categories.map((_, i) => i),
    labels: { formatter() { return categories[this.value]; }, style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: BATCH, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    title: { text: LIFESPAN, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, states: { inactive: { opacity: 1 } } } },
  series: [
    ...boxSeries,
    {
      type: "line",
      name: "Median",
      color: t.ink,
      lineWidth: 3,
      marker: { enabled: false },
      enableMouseTracking: false,
      data: stats.flatMap((s, i) => [[i - WAIST, s.median], [i + WAIST, s.median], null]),
    },
    ...stats.map((s, i) => ({
      type: "scatter",
      name: `${categories[i]} outliers`,
      data: s.outliers.map((v) => [i, v]),
      enableMouseTracking: false,
      marker: {
        symbol: "circle",
        radius: 7.5,
        fillColor: t.pageBg,
        lineColor: t.palette[i % t.palette.length],
        lineWidth: 2,
      },
    })),
    ...(pair
      ? [{
          type: "line",
          name: "Significant difference",
          color: t.inkSoft,
          lineWidth: 1.5,
          marker: { enabled: false },
          enableMouseTracking: false,
          data: [
            [pair.i, bracketY - span * 0.025],
            [pair.i, bracketY],
            {
              x: (pair.i + pair.j) / 2,
              y: bracketY,
              dataLabels: {
                enabled: true,
                format: "significant (95% CI)",
                style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
              },
            },
            [pair.j, bracketY],
            [pair.j, bracketY - span * 0.025],
          ],
        }]
      : []),
  ],
});
