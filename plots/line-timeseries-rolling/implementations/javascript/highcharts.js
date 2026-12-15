// anyplot.ai
// line-timeseries-rolling: Time Series with Rolling Average Overlay
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const WINDOW = 24; // rolling window, in rows (hourly readings, so 24 hours)

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const TEMPERATURE = "Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// (hourly sensor readings: diurnal cycle + multi-day drift + noise, fixed-seed LCG)
const data = (() => {
  let seed = 42;
  const lcgRandom = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const start = Date.UTC(2024, 5, 1, 0, 0, 0);
  const rows = [];
  for (let i = 0; i < 240; i += 1) {
    const diurnal = 6 * Math.sin((2 * Math.PI * (i % 24)) / 24 - Math.PI / 2);
    const drift = 2 * Math.sin((2 * Math.PI * i) / (24 * 6));
    const noise = (lcgRandom() - 0.5) * 3.5;
    rows.push({
      [DATE]: new Date(start + i * 3600 * 1000).toISOString(),
      [TEMPERATURE]: Number((18 + diurnal + drift + noise).toFixed(2)),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const rawSeries = rows.map((d) => [new Date(d[DATE]).getTime(), d[TEMPERATURE]]);

// The average starts once its window is full, so it covers a shorter span.
const rollingSeries = [];
for (let i = WINDOW - 1; i < rawSeries.length; i += 1) {
  let sum = 0;
  for (let w = i - WINDOW + 1; w <= i; w += 1) {
    sum += rawSeries[w][1];
  }
  rollingSeries.push([rawSeries[i][0], Number((sum / WINDOW).toFixed(2))]);
}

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
    text: "line-timeseries-rolling · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Hourly sensor temperature with ${WINDOW}-hour rolling average`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: {
      text: TEMPERATURE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    {
      name: "Raw Data",
      data: rawSeries,
      color: t.palette[0],
      opacity: 0.35,
      lineWidth: 1.5,
      zIndex: 1,
    },
    {
      name: `Rolling Average (${WINDOW}-Hour)`,
      data: rollingSeries,
      color: t.palette[1],
      lineWidth: 3.5,
      zIndex: 2,
    },
  ],
});
