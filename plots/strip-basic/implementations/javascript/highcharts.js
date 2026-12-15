// anyplot.ai
// strip-basic: Basic Strip Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Treatment group"; // role: category
const RELIEF = "Time to Symptom Relief (minutes)"; // role: value

// Seeded generator (the browser has no seeded RNG)
let seed = 42;
function nextUniform() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function nextGaussian() {
  const u1 = Math.max(nextUniform(), 1e-9);
  const u2 = nextUniform();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Data: replace this block with your own records, one object per row
const trial = [
  { name: "Placebo", mean: 62, sd: 11 },
  { name: "Low Dose", mean: 48, sd: 10 },
  { name: "Standard Dose", mean: 35, sd: 9 },
  { name: "High Dose", mean: 26, sd: 8 },
];
const data = trial.flatMap((g) =>
  Array.from({ length: 45 }, () => ({
    [GROUP]: g.name,
    [RELIEF]: Math.round(Math.max(5, g.mean + nextGaussian() * g.sd) * 10) / 10,
  })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))];
const groupValues = groups.map((name) =>
  data.filter((d) => d[GROUP] === name).map((d) => d[RELIEF]),
);

const series = groups.map((name, i) => ({
  name,
  color: t.palette[i % t.palette.length],
  showInLegend: false,
  marker: {
    fillColor: hexToRgba(t.palette[i % t.palette.length], 0.6),
    lineWidth: 1,
    lineColor: t.pageBg,
  },
  data: groupValues[i].map((value) => [i, value]),
}));

const meanSeries = {
  name: "Group Mean",
  showInLegend: true,
  color: t.ink,
  jitter: { x: 0, y: 0 },
  marker: {
    symbol: "diamond",
    radius: 8,
    fillColor: t.ink,
    lineWidth: 2,
    lineColor: t.pageBg,
  },
  dataLabels: {
    enabled: true,
    format: "{y:.1f} min",
    y: -14,
    style: { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "none" },
  },
  data: groupValues.map((values, i) => [
    i,
    Math.round((values.reduce((sum, v) => sum + v, 0) / values.length) * 10) / 10,
  ]),
};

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
    text: "strip-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: groups,
    title: {
      text: GROUP,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: RELIEF,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      jitter: { x: 0.3, y: 0 },
      marker: { radius: 6, symbol: "circle" },
    },
  },
  series: [...series, meanSeries],
});
