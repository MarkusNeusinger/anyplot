// anyplot.ai
// line-stepwise: Step Line Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of Day";  // role: x
const INSTANCES = "Active Server Instances";  // role: y

// Data: active instance count of an autoscaling web-server cluster, sampled
// every 20 minutes. The group only resizes on the hour, so within an hour the
// three samples repeat the same count until the next scaling decision.
const hourlyInstances = [
  3, 3, 2, 2, 2, 2, 3, 4, 6, 8, 10, 12,
  13, 14, 14, 13, 12, 10, 8, 6, 5, 4, 4, 3,
];
const samplesPerHour = 3;
const data = hourlyInstances.flatMap((value, hour) =>
  Array.from({ length: samplesPerHour }, (_, sample) => ({
    [HOUR]: hour + sample / samplesPerHour,
    [INSTANCES]: value,
  })),
);

// Plot: reads only data and the constants above
const xs = data.map((d) => d[HOUR]);
const ys = data.map((d) => d[INSTANCES]);
const peakValue = Math.max(...ys);
const peakX = xs[ys.indexOf(peakValue)];

const points = data.map((d, i) => {
  const point = { x: d[HOUR], y: d[INSTANCES] };
  // Mark the instant the value changes, so the discrete step change (not a
  // smooth ramp) reads at a glance.
  if (i === 0 || d[INSTANCES] !== ys[i - 1]) {
    point.marker = { enabled: true, radius: 4, fillColor: t.palette[0] };
  }
  if (d[HOUR] === peakX) {
    point.dataLabels = {
      enabled: true,
      format: "Peak: {y} instances",
      style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
      y: -16,
    };
  }
  return point;
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-stepwise · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: HOUR, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: Math.min(...xs),
    max: Math.ceil(Math.max(...xs)) + 1,
    tickInterval: 4,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: INSTANCES, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    min: 0,
    max: Math.ceil((peakValue * 1.25) / 2) * 2,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    // Post-alignment step: the new count takes effect exactly at the hour it
    // starts, matching the autoscaler's actual resize instant.
    area: {
      step: "right",
      lineWidth: 2.5,
      fillOpacity: 0.12,
      marker: { enabled: false },
      dataLabels: { enabled: false },
    },
  },
  series: [{ name: INSTANCES, data: points, color: t.palette[0] }],
});
