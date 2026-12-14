// anyplot.ai
// area-basic: Basic Area Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-20

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time of Day (UTC)"; // role: x
const CPU = "CPU Utilization (%)"; // role: y

// Data: replace this block with your own records, one object per row.
// Web server CPU utilization sampled every 30 minutes over a 24-hour window.
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
};
const random = makeLcg(42);
const data = Array.from({ length: 48 }, (_, step) => {
  const hour = step * 0.5;
  const dailyCurve = 20 + 58 * Math.exp(-((hour - 14.5) ** 2) / (2 * 4.2 ** 2));
  const noise = (random() - 0.5) * 7;
  const percent = Math.max(3, Math.min(97, dailyCurve + noise));
  const time = new Date(Date.UTC(2026, 0, 12, Math.floor(hour), (hour % 1) * 60));
  return { [TIME]: time.toISOString(), [CPU]: Math.round(percent * 10) / 10 };
});

// Plot: reads only data and the constants above
Highcharts.chart("container", {
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "area-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Web server CPU utilization, 24-hour sample",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  time: { timezone: "UTC" },
  xAxis: {
    type: "datetime",
    tickInterval: 4 * 3600 * 1000,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value:%H:%M}",
    },
    title: {
      text: TIME,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  yAxis: {
    min: 0,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value}%",
    },
    title: {
      text: CPU,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 3,
      lineColor: t.palette[0],
      fillColor: {
        linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
        stops: [
          [0, Highcharts.color(t.palette[0]).setOpacity(0.45).get("rgba")],
          [1, Highcharts.color(t.palette[0]).setOpacity(0.02).get("rgba")],
        ],
      },
      marker: { enabled: false, states: { hover: { enabled: true, radius: 5 } } },
      states: { hover: { lineWidthPlus: 0 } },
    },
  },
  series: [{ name: CPU, data: data.map((d) => [new Date(d[TIME]).getTime(), d[CPU]]) }],
});
