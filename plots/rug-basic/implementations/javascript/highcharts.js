// anyplot.ai
// rug-basic: Basic Rug Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SCREEN_TIME = "Daily Screen Time (hours)"; // role: values

// Data: daily screen time of survey respondents, a light-use cluster and a
// heavy-use cluster with a gap between them, plus a few high-end outliers
// (fixed-seed LCG, so every render is identical)
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const gaussian = (mean, sd) => {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
};
const hours = [];
for (let i = 0; i < 220; i++) hours.push(Math.max(0.1, gaussian(2.0, 0.6)));
for (let i = 0; i < 130; i++) hours.push(Math.max(0.1, gaussian(6.4, 0.9)));
hours.push(9.6, 10.3, 11.1, 12.4, 13.0, 9.9);
const data = hours.map((v) => ({ [SCREEN_TIME]: v }));

// Plot: reads only data and the constants above
const values = data.map((d) => d[SCREEN_TIME]).filter((v) => v != null);
const rugData = values.map((v) => [v, 1]);

// Gaussian kernel density estimate that complements the rug
const bandwidth = 0.55;
const xStart = Math.min(0, Math.floor(Math.min(...values)));
const xEnd = Math.max(...values) + 0.5;
const kdeCurve = [];
for (let x = xStart; x <= xEnd; x += 0.1) {
  let sum = 0;
  for (const v of values) {
    const u = (x - v) / bandwidth;
    sum += Math.exp(-0.5 * u * u);
  }
  kdeCurve.push([Number(x.toFixed(2)), sum / (values.length * bandwidth * Math.sqrt(2 * Math.PI))]);
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "rug-basic · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Daily screen time reported by " + values.length + " survey respondents",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    title: { text: SCREEN_TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: xStart, tickInterval: 2, minPadding: 0.02, maxPadding: 0.04,
  },
  // Two stacked panes on one xAxis: the density curve on top, the rug strip below
  yAxis: [{
    visible: false,
    top: "0%", height: "72%",
    min: 0,
  }, {
    visible: false,
    top: "78%", height: "22%",
    min: 0, max: 1.1,
  }],
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg, borderWidth: 0,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: "",
    pointFormatter: function () {
      return "Screen time: <b>" + this.x.toFixed(1) + " h</b>";
    },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      pointWidth: 4,
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 0,
      color: Highcharts.color(t.palette[0]).setOpacity(0.55).get("rgba"),
      states: { hover: { brightness: 0.1 } },
    },
    areaspline: {
      lineWidth: 2,
      fillOpacity: 0.18,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  },
  series: [
    { name: "Density", type: "areaspline", yAxis: 0, color: t.palette[0], data: kdeCurve },
    { name: "Respondent", type: "column", yAxis: 1, data: rugData },
  ],
});
