// anyplot.ai
// line-stepwise: Step Line Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of Day"; // role: x
const INSTANCES = "Active Server Instances"; // role: y

// Data
// Active instance count of an autoscaling web-server cluster, sampled every
// 20 minutes. The group only resizes on the hour, so within an hour the
// three samples repeat the same count until the next scaling decision.
const hourlyInstances = [
  3, 3, 2, 2, 2, 2, 3, 4, 6, 8, 10, 12,
  13, 14, 14, 13, 12, 10, 8, 6, 5, 4, 4, 3,
];
const data = hourlyInstances.flatMap((count, hour) =>
  [0, 1, 2].map((sample) => ({ [HOUR]: hour + sample / 3, [INSTANCES]: count })),
);

// Plot
const peakValue = Math.max(...data.map((d) => d[INSTANCES]));
const peakIndex = data.findIndex((d) => d[INSTANCES] === peakValue);
const points = data.map((d, i) => {
  const point = { x: d[HOUR], y: d[INSTANCES] };
  // Mark the instant the autoscaler actually resizes the group, so the
  // discrete step change (not a smooth ramp) reads at a glance.
  if (i === 0 || d[INSTANCES] !== data[i - 1][INSTANCES]) {
    point.marker = { enabled: true, radius: 4, fillColor: t.palette[0] };
  }
  if (i === peakIndex) {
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
    min: Math.floor(Math.min(...data.map((d) => d[HOUR]))),
    max: Math.ceil(Math.max(...data.map((d) => d[HOUR]))),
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
    // Highcharts' "right" step holds each value until the next sample.
    // A low-opacity fill under the step line adds visual hierarchy beyond a
    // bare line, and per-point markers/dataLabels above call out the
    // discrete change points and the peak instance count.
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
