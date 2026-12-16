// anyplot.ai
// span-basic: Basic Span Plot (Highlighted Region)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const VERTICAL = "vertical"; // spans the x axis
const HORIZONTAL = "horizontal"; // spans the y axis

// Columns: set these to your data's column names
const START = "start"; // role: start
const END = "end"; // role: end
const DIRECTION = "direction"; // role: direction
const DAY = "Day of Quarter"; // context series: x axis
const LATENCY = "Response Latency (ms)"; // context series: y axis

// Data: one record per span; the latency line they sit over is generated below
const data = [
  { [START]: 14, [END]: 18, [DIRECTION]: "vertical" },
  { [START]: 39, [END]: 43, [DIRECTION]: "vertical" },
  { [START]: 100, [END]: 150, [DIRECTION]: "horizontal" },
];

// Plot: reads only data and the constants above
const vertical = data.filter((d) => d[DIRECTION] === VERTICAL);
const horizontal = data.filter((d) => d[DIRECTION] === HORIZONTAL);
let seed = 42;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const inWindow = (day) => vertical.some((w) => day >= w[START] && day <= w[END]);
const latency = Array.from({ length: 60 }, (_, day) => {
  const baseline = 120 + 15 * Math.sin(day / 9);
  const spike = inWindow(day) ? 180 + 60 * nextRandom() : 0;
  const noise = (nextRandom() - 0.5) * 16;
  return { [DAY]: day, [LATENCY]: Math.round(baseline + spike + noise) };
});
const days = latency.map((d) => d[DAY]);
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
    text: "span-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "API response latency with scheduled maintenance windows highlighted",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: DAY, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: Math.min(...days),
    max: Math.max(...days),
    tickInterval: 10,
    plotBands: vertical.map((w, i) => ({
      from: w[START],
      to: w[END],
      color: `${t.amber}40`,
      borderColor: t.amber,
      borderWidth: 1,
      label: {
        text: `Maintenance ${i + 1}`,
        style: { color: t.inkSoft, fontSize: "13px" },
        rotation: 0,
        y: 20,
      },
    })),
  },
  yAxis: {
    title: { text: LATENCY, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: horizontal.map((w) => ({
        from: w[START],
        to: w[END],
        color: `${t.amber}40`,
        borderColor: t.amber,
        borderWidth: 1,
        label: {
          text: "Normal range",
          align: "center",
          verticalAlign: "top",
          style: { color: t.inkSoft, fontSize: "13px" },
          y: 16,
        },
    })),
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false }, lineWidth: 2.5 },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: "Day {point.x}<br/>",
    pointFormat: "{point.y} ms",
  },
  series: [
    {
      name: "Latency",
      data: latency.map((d) => [d[DAY], d[LATENCY]]),
      color: t.palette[0],
    },
  ],
});
