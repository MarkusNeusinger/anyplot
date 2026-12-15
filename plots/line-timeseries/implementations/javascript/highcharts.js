// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-10-31
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const TEMPERATURE = "Avg. Temperature (°C)"; // role: value

// Data: daily average temperature (°C) across 2024 (leap year), a seasonal
// cycle plus noise from a tiny fixed-seed LCG (no seeded RNG in the browser)
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const nextRandom = makeLcg(42);
const data = Array.from({ length: 366 }, (_, day) => {
  const seasonal = 12 + 10 * Math.sin(((day - 100) / 365) * 2 * Math.PI);
  const noise = (nextRandom() - 0.5) * 4;
  return {
    [DAY]: new Date(Date.UTC(2024, 0, 1 + day)).toISOString(),
    [TEMPERATURE]: Math.round((seasonal + noise) * 10) / 10,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null && d[TEMPERATURE] != null);
const points = rows.map((d) => [new Date(d[DAY]).getTime(), d[TEMPERATURE]]);

// Annual mean plus the seasonal peak and trough, called out as a dashed
// reference line and two flagged points
const values = points.map((p) => p[1]);
const average = Math.round((values.reduce((a, b) => a + b, 0) / values.length) * 10) / 10;
const peak = points[values.indexOf(Math.max(...values))];
const trough = points[values.indexOf(Math.min(...values))];

const calloutMarker = {
  enabled: true,
  radius: 6,
  fillColor: t.palette[0],
  lineWidth: 2,
  lineColor: t.ink,
};
const labelStyle = { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" };
const series = points.map((point) => {
  if (point === peak) {
    return {
      x: point[0],
      y: point[1],
      marker: calloutMarker,
      dataLabels: { enabled: true, format: "Peak: {y}°C", y: -16, style: labelStyle },
    };
  }
  if (point === trough) {
    return {
      x: point[0],
      y: point[1],
      marker: calloutMarker,
      dataLabels: {
        enabled: true,
        format: "Low: {y}°C",
        verticalAlign: "top",
        align: "left",
        x: -8,
        y: 12,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: labelStyle,
      },
    };
  }
  return point;
});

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
    text: "line-timeseries · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DAY, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    // Headroom below the trough so its label fits under the marker.
    softMin: trough[1] - 3,
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: average,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 1.5,
        zIndex: 5,
        label: {
          text: `Annual avg: ${average}°C`,
          align: "right",
          x: -10,
          y: -6,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    line: {
      lineWidth: 2.5,
      marker: { enabled: false },
      dataLabels: { enabled: false },
    },
  },
  series: [{ name: TEMPERATURE, data: series }],
});
