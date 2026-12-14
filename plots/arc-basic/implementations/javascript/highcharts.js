// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source stage";  // role: source
const TARGET = "Target stage";  // role: target
const WEIGHT = "Coupling strength";  // role: weights

// Data: CI/CD pipeline stage dependencies, one object per connection
const data = [
  { [SOURCE]: "Checkout", [TARGET]: "Lint", [WEIGHT]: 4 },
  { [SOURCE]: "Checkout", [TARGET]: "UnitTest", [WEIGHT]: 5 },
  { [SOURCE]: "Checkout", [TARGET]: "Build", [WEIGHT]: 7 },
  { [SOURCE]: "Lint", [TARGET]: "Build", [WEIGHT]: 3 },
  { [SOURCE]: "UnitTest", [TARGET]: "Build", [WEIGHT]: 6 },
  { [SOURCE]: "UnitTest", [TARGET]: "IntegrationTest", [WEIGHT]: 5 },
  { [SOURCE]: "Build", [TARGET]: "IntegrationTest", [WEIGHT]: 8 },
  { [SOURCE]: "IntegrationTest", [TARGET]: "SecurityScan", [WEIGHT]: 4 },
  { [SOURCE]: "SecurityScan", [TARGET]: "PackageArtifact", [WEIGHT]: 3 },
  { [SOURCE]: "Build", [TARGET]: "PackageArtifact", [WEIGHT]: 6 },
  { [SOURCE]: "PackageArtifact", [TARGET]: "PublishRegistry", [WEIGHT]: 9 },
  { [SOURCE]: "SecurityScan", [TARGET]: "DeployStaging", [WEIGHT]: 2 },
  { [SOURCE]: "PublishRegistry", [TARGET]: "DeployStaging", [WEIGHT]: 7 },
  { [SOURCE]: "PackageArtifact", [TARGET]: "DeployStaging", [WEIGHT]: 5 },
  { [SOURCE]: "DeployStaging", [TARGET]: "SmokeTest", [WEIGHT]: 8 },
  { [SOURCE]: "DeployStaging", [TARGET]: "LoadTest", [WEIGHT]: 4 },
  { [SOURCE]: "IntegrationTest", [TARGET]: "SmokeTest", [WEIGHT]: 3 },
  { [SOURCE]: "SmokeTest", [TARGET]: "ApproveGate", [WEIGHT]: 6 },
  { [SOURCE]: "LoadTest", [TARGET]: "ApproveGate", [WEIGHT]: 5 },
  { [SOURCE]: "ApproveGate", [TARGET]: "DeployProd", [WEIGHT]: 9 },
  { [SOURCE]: "DeployProd", [TARGET]: "Monitor", [WEIGHT]: 7 },
  { [SOURCE]: "Checkout", [TARGET]: "Monitor", [WEIGHT]: 2 },
  { [SOURCE]: "Build", [TARGET]: "Monitor", [WEIGHT]: 2 },
];

// Plot: nodes in order of first appearance; each arc is a half-ellipse line series
const nodes = [...new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]]))];
const position = Object.fromEntries(nodes.map((name, i) => [name, i]));
const maxWeight = Math.max(...data.map((d) => d[WEIGHT]));
const maxDistance = Math.max(...data.map((d) => Math.abs(position[d[SOURCE]] - position[d[TARGET]])));
const STEPS = 48;

const arcSeries = data.map((d) => {
  const a = position[d[SOURCE]];
  const b = position[d[TARGET]];
  const radius = Math.abs(b - a) / 2;
  const centre = (a + b) / 2;
  const points = Array.from({ length: STEPS + 1 }, (_, i) => {
    const angle = Math.PI * (1 - i / STEPS);
    return [centre + radius * Math.cos(angle), radius * Math.sin(angle)];
  });
  return {
    type: "line",
    name: `${d[SOURCE]} – ${d[TARGET]}`,
    data: points,
    color: t.palette[0],
    lineWidth: 1.5 + (d[WEIGHT] / maxWeight) * 4.5,
    opacity: 0.55 + (d[WEIGHT] / maxWeight) * 0.35,
    marker: { enabled: false },
    enableMouseTracking: false,
    states: { inactive: { enabled: false } },
    zIndex: 1,
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90,
    marginBottom: 150,
    marginLeft: 40,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "arc-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 30,
  },
  subtitle: {
    text: "CI/CD pipeline dependencies — arc height = stage distance, thickness/opacity = coupling strength",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -0.5,
    max: nodes.length - 0.5,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: 0,
    max: (maxDistance / 2) * 1.04,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [
    ...arcSeries,
    {
      type: "scatter",
      name: "Pipeline stages",
      data: nodes.map((name, i) => ({ x: i, y: 0, name })),
      clip: false,
      zIndex: 2,
      enableMouseTracking: false,
      marker: { symbol: "circle", radius: 7, fillColor: t.ink, lineColor: t.pageBg, lineWidth: 1.5 },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        rotation: -55,
        align: "right",
        verticalAlign: "top",
        crop: false,
        overflow: "allow",
        y: 14,
        x: -2,
        style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      },
    },
  ],
});
