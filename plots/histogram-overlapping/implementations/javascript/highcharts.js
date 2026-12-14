// anyplot.ai
// histogram-overlapping: Overlapping Histograms
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Group"; // role: group
const REACTION_TIME = "Reaction Time (ms)"; // role: values

// Deterministic LCG + Box-Muller sampler (the browser has no seeded RNG)
let seed = 42;
function nextUniform() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function nextNormal(mean, sd) {
  const u1 = Math.max(nextUniform(), 1e-9);
  const u2 = nextUniform();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
}

// Data: replace this block with your own records, one object per row
const data = [
  ...Array.from({ length: 220 }, () => ({ [GROUP]: "Control group", [REACTION_TIME]: nextNormal(480, 62) })),
  ...Array.from({ length: 220 }, () => ({ [GROUP]: "Treatment group", [REACTION_TIME]: nextNormal(428, 55) })),
];

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))].filter((g) => g != null);
const valuesOf = (group) => data.filter((d) => d[GROUP] === group && d[REACTION_TIME] != null).map((d) => d[REACTION_TIME]);
const mean = (values) => values.reduce((sum, v) => sum + v, 0) / values.length;

// Shared bin edges across all groups so bars cover the same intervals
const binWidth = 20;
const allValues = data.map((d) => d[REACTION_TIME]).filter((v) => v != null);
const binStart = Math.floor(Math.min(...allValues) / binWidth) * binWidth;
const binEnd = Math.ceil(Math.max(...allValues) / binWidth) * binWidth;

const buildHistogram = (values) => {
  const bins = [];
  for (let edge = binStart; edge < binEnd; edge += binWidth) {
    bins.push([edge + binWidth / 2, values.filter((v) => v >= edge && v < edge + binWidth).length]);
  }
  return bins;
};

const means = groups.map((g) => mean(valuesOf(g)));
const overallMean = mean(allValues);
const fastest = means.indexOf(Math.min(...means));
const gap = Math.round(Math.max(...means) - Math.min(...means));
const perGroup = Math.min(...groups.map((g) => valuesOf(g).length));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "histogram-overlapping · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `n = ${perGroup} trials per group · ${groups[fastest]} reacts ${gap} ms faster on average`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: REACTION_TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: binStart,
    max: binEnd,
    plotLines: groups.map((g, i) => ({
      value: means[i],
      color: t.palette[i],
      width: 2,
      dashStyle: "Dash",
      zIndex: 5,
      label: {
        text: `${g.replace(" group", "")} mean ${Math.round(means[i])} ms`,
        style: { color: t.palette[i], fontSize: "12px", fontWeight: "600" },
        rotation: 0,
        align: means[i] >= overallMean ? "left" : "right",
        x: means[i] >= overallMean ? 4 : -4,
        y: 14 + 18 * i,
      },
    })),
  },
  yAxis: {
    title: { text: "Number of Trials", style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    column: {
      grouping: false,
      groupPadding: 0,
      pointPadding: 0,
      borderWidth: 0,
      borderRadius: 3,
      pointRange: binWidth,
      opacity: 0.55,
    },
    series: { animation: false },
  },
  series: groups.map((g) => ({ name: g, data: buildHistogram(valuesOf(g)) })),
});
