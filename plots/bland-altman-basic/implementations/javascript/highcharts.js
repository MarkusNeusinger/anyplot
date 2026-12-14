// anyplot.ai
// bland-altman-basic: Bland-Altman Agreement Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-11

const t = window.ANYPLOT_TOKENS;

// Deterministic seeded generator (the browser has no seeded RNG)
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) % 2147483648;
    return s / 2147483648;
  };
}

// Columns: set these to your data's column names
const DEVICE_A = "Device A (mmHg)"; // role: method1
const DEVICE_B = "Device B (mmHg)"; // role: method2

// Data: paired systolic blood pressure readings from two sphygmomanometers
const lcg = makeLcg(42);
const randNormal = () => {
  const u1 = lcg() || 1e-9;
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const data = Array.from({ length: 90 }, () => {
  const trueSystolic = 100 + lcg() * 80;
  return {
    [DEVICE_A]: trueSystolic + randNormal() * 2.5,
    [DEVICE_B]: trueSystolic + 1.5 + randNormal() * 3,
  };
});

// Plot: reads only data and the constants above
const points = data.map((d) => ({
  x: (d[DEVICE_A] + d[DEVICE_B]) / 2,
  y: d[DEVICE_A] - d[DEVICE_B],
  deviceA: d[DEVICE_A],
  deviceB: d[DEVICE_B],
}));
const diffs = points.map((p) => p.y);
const bias = diffs.reduce((a, b) => a + b, 0) / diffs.length;
const sd = Math.sqrt(
  diffs.reduce((a, b) => a + (b - bias) ** 2, 0) / (diffs.length - 1),
);
const upperLoA = bias + 1.96 * sd;
const lowerLoA = bias - 1.96 * sd;

const lineLabel = (text, color, weight) => ({
  text,
  align: "right",
  textAlign: "left",
  x: 14,
  y: 4,
  style: { color, fontSize: "14px", fontWeight: weight },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 150,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bland-altman-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: "Mean of Two Devices (mmHg)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: "Difference: Device A − Device B (mmHg)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: bias,
        color: t.ink,
        width: 2,
        dashStyle: "Solid",
        zIndex: 5,
        label: lineLabel(`Bias: ${bias.toFixed(1)}`, t.ink, "600"),
      },
      {
        value: upperLoA,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 5,
        label: lineLabel(`+1.96 SD: ${upperLoA.toFixed(1)}`, t.inkSoft, "400"),
      },
      {
        value: lowerLoA,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 5,
        label: lineLabel(`−1.96 SD: ${lowerLoA.toFixed(1)}`, t.inkSoft, "400"),
      },
    ],
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      return (
        `Device A: ${this.point.deviceA.toFixed(1)} mmHg<br>` +
        `Device B: ${this.point.deviceB.toFixed(1)} mmHg<br>` +
        `<b>Difference: ${this.point.y.toFixed(1)} mmHg</b>`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: {
        radius: 5,
        fillOpacity: 0.55,
        lineWidth: 1,
        lineColor: t.pageBg,
      },
    },
  },
  series: [
    {
      name: "Paired Measurements",
      data: points,
      color: t.palette[0],
    },
  ],
});
