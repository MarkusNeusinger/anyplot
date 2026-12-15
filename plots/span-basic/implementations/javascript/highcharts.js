// anyplot.ai
// span-basic: Basic Span Plot (Highlighted Region)
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day of Quarter"; // role: x
const LATENCY = "Response Latency (ms)"; // role: value

// Spans: vertical ranges on the day axis, horizontal range on the latency axis
const maintenanceWindows = [
  { from: 14, to: 18 },
  { from: 39, to: 43 },
];
const normalRange = { from: 100, to: 150 };

// Data: replace this block with your own records, one object per row
let seed = 42;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const inWindow = (day) => maintenanceWindows.some((w) => day >= w.from && day <= w.to);
const data = Array.from({ length: 60 }, (_, day) => {
  const baseline = 120 + 15 * Math.sin(day / 9);
  const spike = inWindow(day) ? 180 + 60 * nextRandom() : 0;
  const noise = (nextRandom() - 0.5) * 16;
  return { [DAY]: day, [LATENCY]: Math.round(baseline + spike + noise) };
});

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);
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
    plotBands: maintenanceWindows.map((w, i) => ({
      from: w.from,
      to: w.to,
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
    plotBands: [
      {
        from: normalRange.from,
        to: normalRange.to,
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
      },
    ],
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
      data: data.map((d) => [d[DAY], d[LATENCY]]),
      color: t.palette[0],
    },
  ],
});
