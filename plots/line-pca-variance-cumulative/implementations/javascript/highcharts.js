// anyplot.ai
// line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const THRESHOLDS = [0.9, 0.95]; // common variance targets for choosing the component count

// Columns: set these to your data's column names
const COMPONENT = "Number of Components"; // role: n_components
const RATIO = "Explained variance ratio"; // role: explained_variance_ratio

// Data: replace this block with your own records, one object per component.
// Simulated PCA eigenvalues of a 15-sensor manufacturing quality-control dataset.
const eigenvalues = [312, 198, 137, 94, 71, 54, 42, 33, 27, 22, 18, 15, 12, 10, 8];
const eigenTotal = eigenvalues.reduce((sum, v) => sum + v, 0);
const data = eigenvalues.map((v, i) => ({ [COMPONENT]: i + 1, [RATIO]: v / eigenTotal }));

// Plot: reads only data and the constants above
const individualRatio = data.map((d) => d[RATIO]);
const cumulativeRatio = individualRatio.reduce((acc, v, i) => {
  acc.push((i > 0 ? acc[i - 1] : 0) + v);
  return acc;
}, []);

// Elbow detection: point of max perpendicular distance from the chord
// connecting the first and last cumulative points (standard elbow heuristic).
const x1 = 0;
const y1 = cumulativeRatio[0];
const x2 = cumulativeRatio.length - 1;
const y2 = cumulativeRatio[cumulativeRatio.length - 1];
const chordLength = Math.hypot(x2 - x1, y2 - y1);
const distances = cumulativeRatio.map(
  (y, i) => Math.abs((y2 - y1) * i - (x2 - x1) * y + x2 * y1 - y2 * x1) / chordLength
);
const elbowIndex = distances.indexOf(Math.max(...distances));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-pca-variance-cumulative · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: data.map((d) => String(d[COMPONENT])),
    title: { text: COMPONENT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: [
    {
      title: { text: "Individual Variance Ratio", style: { color: t.inkSoft, fontSize: "16px" } },
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        formatter() {
          return Math.round(this.value * 100) + "%";
        },
      },
      gridLineColor: t.grid,
      max: Math.max(...individualRatio) * 1.6,
    },
    {
      title: { text: "Cumulative Explained Variance", style: { color: t.inkSoft, fontSize: "16px" } },
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        formatter() {
          return Math.round(this.value * 100) + "%";
        },
      },
      gridLineWidth: 0,
      min: 0,
      max: 1,
      endOnTick: false,
      opposite: true,
      plotLines: THRESHOLDS.map((value) => ({
        value,
        color: t.amber,
        dashStyle: "Dash",
        width: 1.5,
        label: { text: Math.round(value * 100) + "%", style: { color: t.inkSoft, fontSize: "13px" }, align: "left", x: 4 },
      })),
    },
  ],
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: { borderWidth: 0, opacity: 0.55 },
  },
  series: [
    {
      type: "column",
      name: "Individual variance",
      data: individualRatio,
      yAxis: 0,
      color: t.palette[0],
    },
    {
      type: "line",
      name: "Cumulative variance",
      data: cumulativeRatio.map((v, i) =>
        i === elbowIndex
          ? { y: v, marker: { radius: 8, symbol: "diamond", fillColor: t.palette[1], lineColor: t.ink, lineWidth: 1.5 } }
          : v
      ),
      yAxis: 1,
      color: t.palette[1],
      lineWidth: 2.5,
      marker: { radius: 5, fillColor: t.palette[1], lineColor: t.pageBg, lineWidth: 1 },
      dataLabels: {
        enabled: true,
        formatter() {
          return this.point.index === elbowIndex ? "Elbow" : null;
        },
        style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
        y: -16,
      },
    },
  ],
});
