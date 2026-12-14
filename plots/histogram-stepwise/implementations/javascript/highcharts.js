// anyplot.ai
// histogram-stepwise: Step Histogram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Tiny LCG so the browser (no seeded Math.random) still reproduces the sample.
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Constants
const BIN_COUNT = 22;

// Columns: set these to your data's column names
const VALUES = ["Morning Class", "Evening Class"]; // role: values

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
const morning = Array.from({ length: 400 }, () => randNormal(72, 9));
const evening = Array.from({ length: 400 }, () => randNormal(78, 7));
const data = morning.map((score, i) => ({ [VALUES[0]]: score, [VALUES[1]]: evening[i] }));

// Plot: reads only data and the constants above
const columnValues = (name) => data.map((d) => d[name]).filter((v) => v != null);
const classes = VALUES;
const scores = classes.flatMap(columnValues);

// Shared bin edges so every step outline overlays on the same axis.
const dataMin = Math.min(...scores);
const dataMax = Math.max(...scores);
const binWidth = (dataMax - dataMin) / BIN_COUNT;
const edges = Array.from({ length: BIN_COUNT + 1 }, (_, i) => dataMin + i * binWidth);

function histogram(values) {
  const counts = new Array(BIN_COUNT).fill(0);
  values.forEach((v) => {
    const idx = Math.min(Math.max(Math.floor((v - dataMin) / binWidth), 0), BIN_COUNT - 1);
    counts[idx] += 1;
  });
  return counts;
}

// One (left-edge, count) point per bin plus a leading/trailing zero: with
// `plotOptions.series.step: "left"` Highcharts draws the horizontal bin
// segments and vertical connectors itself, dropping to zero at both ends.
function stepPoints(counts) {
  return [[edges[0], 0], ...counts.map((count, i) => [edges[i], count]), [edges[BIN_COUNT], 0]];
}

const countsByClass = classes.map((name) =>
  histogram(columnValues(name)),
);

// Callout on the modal (tallest) bin across all classes.
let peakSeries = 0;
let peakIdx = 0;
countsByClass.forEach((counts, s) =>
  counts.forEach((count, i) => {
    if (count > countsByClass[peakSeries][peakIdx]) {
      peakSeries = s;
      peakIdx = i;
    }
  }),
);
const peakCount = countsByClass[peakSeries][peakIdx];
const peakX = (edges[peakIdx] + edges[peakIdx + 1]) / 2;

Highcharts.chart("container", {
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load() {
        const chart = this;
        const px = chart.xAxis[0].toPixels(peakX);
        const py = Math.max(chart.yAxis[0].toPixels(peakCount), chart.plotTop + 14);
        const labelOnRight = px < chart.plotLeft + chart.plotWidth / 2;
        chart.renderer
          .circle(px, py, 5)
          .attr({ fill: t.palette[peakSeries], stroke: t.pageBg, "stroke-width": 2, zIndex: 6 })
          .add();
        chart.renderer
          .text(`Modal bin · ${classes[peakSeries]}: ${peakCount} students`, px + (labelOnRight ? 10 : -10), py - 12)
          .css({ color: t.ink, fontSize: "13px", fontWeight: "600" })
          .attr({ align: labelOnRight ? "left" : "right" })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "histogram-stepwise · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: "Exam Score", style: { color: t.inkSoft, fontSize: "16px" } },
    min: edges[0],
    max: edges[edges.length - 1],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Number of Students", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "Score {point.x:.1f}<br/>Count: <b>{point.y}</b>",
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      lineWidth: 3,
      step: "left",
      states: { hover: { lineWidthPlus: 0 } },
    },
  },
  series: classes.map((name, s) => ({ name, data: stepPoints(countsByClass[s]) })),
});
