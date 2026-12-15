// anyplot.ai
// scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ANOMALY = "Temperature anomaly (°C)"; // role: value

const LAG_COL = "Lag order k"; // role: lag

// Constants
const TIME = "Observation index"; // legend title: the row order is the time index

// Data: replace this block with your own records, one row per observation in time order
// Synthetic AR(1) series (phi = 0.8) from a fixed-seed LCG, so the render is reproducible
let seed = 42;
const rng = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967295;
};
let level = 0;
const data = Array.from({ length: 200 }, (_, i) => {
  level = 0.8 * level + (rng() - 0.5) * 4;
  return { [ANOMALY]: +level.toFixed(3), [LAG_COL]: 1 };
});

// Plot: reads only data and the constants above
const LAG = data[0][LAG_COL]; // plot y(t) against y(t + k)
const values = data.map((d) => d[ANOMALY]);
const pairs = values.slice(0, values.length - LAG).map((v, i) => ({
  x: v,
  y: values[i + LAG],
  value: i,
}));

// Pearson correlation between y(t) and y(t + k)
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const mx = mean(pairs.map((p) => p.x));
const my = mean(pairs.map((p) => p.y));
const r =
  pairs.reduce((s, p) => s + (p.x - mx) * (p.y - my), 0) /
  Math.sqrt(
    pairs.reduce((s, p) => s + (p.x - mx) ** 2, 0) * pairs.reduce((s, p) => s + (p.y - my) ** 2, 0)
  );

// One shared range on both axes, so y = x runs along the diagonal
const lo = Math.floor(Math.min(...values));
const hi = Math.ceil(Math.max(...values));

// Sequential ramp: interpolate the theme's marks stops at fraction f
const seqColor = (f) => {
  const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
  const k = t.seqMarks.findIndex(([pos]) => pos >= f);
  const [p1, c1] = t.seqMarks[Math.max(k, 1) - 1];
  const [p2, c2] = t.seqMarks[Math.max(k, 1)];
  const w = (f - p1) / (p2 - p1);
  const [a, b] = [hex(c1), hex(c2)];
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * w)).join(",")})`;
};

// Five equal bins of the time index; each is one legend entry
const nBins = 5;
const step = Math.ceil(data.length / nBins);
const bins = Array.from({ length: nBins }, (_, k) => ({ from: k * step, to: Math.min((k + 1) * step, data.length) - 1 }));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    plotBorderWidth: 0,
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "scatter-lag · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `AR(1) series · lag k = ${LAG} · r = ${r.toFixed(3)}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },

  xAxis: {
    title: { text: `y(t) — ${ANOMALY}`, style: { color: t.inkSoft, fontSize: "16px" } },
    min: lo,
    max: hi,
    tickInterval: 2,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: `y(t + ${LAG}) — ${ANOMALY}`, style: { color: t.inkSoft, fontSize: "16px" } },
    min: lo,
    max: hi,
    tickInterval: 2,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },

  legend: {
    enabled: true,
    title: { text: TIME + " (early → late)", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" } },
    layout: "horizontal",
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },

  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 5, symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
      opacity: 0.7,
    },
    line: { marker: { enabled: false }, enableMouseTracking: false },
  },

  series: [
    ...bins.map((b, k) => ({
      name: `${b.from}–${b.to}`,
      type: "scatter",
      data: pairs.filter((p) => p.value >= b.from && p.value <= b.to),
      color: seqColor((k + 0.5) / bins.length),
      zIndex: 2,
    })),
    {
      name: "y = x",
      type: "line",
      data: [
        [lo, lo],
        [hi, hi],
      ],
      color: t.inkSoft,
      dashStyle: "ShortDash",
      lineWidth: 2,
      showInLegend: false,
      zIndex: 1,
    },
  ],
});
