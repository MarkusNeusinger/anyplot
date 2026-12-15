// anyplot.ai
// line-styled: Styled Line Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Time of Day (hours)"; // role: x
const METRICS = ["CPU", "Memory", "Network I/O", "Disk I/O"]; // role: y_

// Data: server resource utilization (%) sampled every 30 minutes over 24 hours.
// Four metrics with distinct daily patterns, so line style carries the difference.
const [CPU, MEMORY, NETWORK, DISK] = METRICS;
const round1 = (v) => Math.round(v * 10) / 10;
const data = Array.from({ length: 49 }, (_, i) => i / 2).map((h) => ({
  [HOUR]: h,
  [CPU]: round1(42 + 22 * Math.sin((h / 24) * 2 * Math.PI - 1.2) + 6 * Math.sin((h / 3) * 2 * Math.PI)),
  [MEMORY]: round1(58 + 9 * Math.sin((h / 24) * 2 * Math.PI - 0.4) + h * 0.15),
  [NETWORK]: round1(30 + 28 * Math.max(0, Math.sin((h / 12) * 2 * Math.PI)) + 4 * Math.sin((h / 1.5) * 2 * Math.PI)),
  [DISK]: round1(18 + 6 * Math.sin((h / 8) * 2 * Math.PI + 0.8) + 0.3 * h),
}));

// Plot: reads only data and the constants above
const metrics = METRICS;
const dashStyles = ["Solid", "Dash", "Dot", "DashDot"];
const lastHour = Math.max(...data.map((d) => d[HOUR]));

// The hour where the first two metrics together are highest, framed by a plotBand
// so one moment stands out among four equally weighted lines.
const [firstMetric, secondMetric] = metrics;
const peakHour = data.reduce((best, d) => (d[firstMetric] + d[secondMetric] > best[firstMetric] + best[secondMetric] ? d : best))[HOUR];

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
    text: "line-styled · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: HOUR, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: 0,
    max: lastHour,
    tickInterval: 4,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return `${this.value}:00`;
      },
    },
    plotBands: [
      {
        from: peakHour - 1,
        to: peakHour + 1,
        color: t.elevatedBg,
        label: {
          text: `${firstMetric} + ${secondMetric} peak`,
          style: { color: t.inkSoft, fontSize: "12px" },
          verticalAlign: "top",
          y: 16,
        },
      },
    ],
  },
  yAxis: {
    title: { text: "Utilization (%)", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolWidth: 64,
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      lineWidth: 3,
    },
  },
  series: metrics.map((metric, i) => ({
    name: metric,
    data: data.map((d) => [d[HOUR], d[metric]]),
    dashStyle: dashStyles[i % dashStyles.length],
  })),
});
