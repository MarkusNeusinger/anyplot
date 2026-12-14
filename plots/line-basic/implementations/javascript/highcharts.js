// anyplot.ai
// line-basic: Basic Line Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

// Columns: set these to your data's column names
const HOUR = "Hour of observation (h)"; // role: x
const TEMPERATURE = "Temperature (°C)"; // role: y

// Data: hourly outdoor temperature over a 48-hour window (two-day trend)
const lcg = makeLcg(42);
const data = Array.from({ length: 49 }, (_, h) => {
  const diurnal = 14 + 9 * Math.sin(((h - 9) / 24) * 2 * Math.PI);
  const drift = 1.5 * Math.sin((h / 48) * Math.PI);
  const noise = (lcg() - 0.5) * 1.2;
  return { [HOUR]: h, [TEMPERATURE]: Math.round((diurnal + drift + noise) * 10) / 10 };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOUR] != null);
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
    text: "line-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: HOUR, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    tickInterval: 6,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false },
    line: {
      lineWidth: 3,
      marker: { enabled: true, radius: 3, fillColor: t.palette[0], lineWidth: 0 },
    },
  },
  series: [
    {
      name: TEMPERATURE,
      type: "line",
      data: rows.map((d) => [d[HOUR], d[TEMPERATURE]]),
      color: t.palette[0],
    },
  ],
});
