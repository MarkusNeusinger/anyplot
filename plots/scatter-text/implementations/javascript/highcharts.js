// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "Language";  // role: label
const X = "t-SNE dimension 1";  // role: x
const Y = "t-SNE dimension 2";  // role: y
const FAMILY = "Language family";  // role: extra

// Data: replace this block with your own records, one object per row.
// Synthetic 2D projection (e.g. a t-SNE/UMAP embedding) of programming
// language names, loosely clustered by language family.
const data = [
  { [LABEL]: "Python", [X]: 1.6, [Y]: 4.8, [FAMILY]: "Data & scientific" },
  { [LABEL]: "R", [X]: 2.6, [Y]: 5.6, [FAMILY]: "Data & scientific" },
  { [LABEL]: "Julia", [X]: 0.6, [Y]: 5.4, [FAMILY]: "Data & scientific" },
  { [LABEL]: "MATLAB", [X]: 3.2, [Y]: 6.6, [FAMILY]: "Data & scientific" },
  { [LABEL]: "SAS", [X]: 3.6, [Y]: 4.4, [FAMILY]: "Data & scientific" },
  { [LABEL]: "JavaScript", [X]: 5.8, [Y]: 1.4, [FAMILY]: "Web & frontend" },
  { [LABEL]: "TypeScript", [X]: 6.6, [Y]: 2.4, [FAMILY]: "Web & frontend" },
  { [LABEL]: "PHP", [X]: 4.8, [Y]: 0.6, [FAMILY]: "Web & frontend" },
  { [LABEL]: "Ruby", [X]: 5.4, [Y]: -0.6, [FAMILY]: "Web & frontend" },
  { [LABEL]: "Dart", [X]: 7.2, [Y]: 1.0, [FAMILY]: "Web & frontend" },
  { [LABEL]: "C", [X]: -2.4, [Y]: -0.4, [FAMILY]: "Systems programming" },
  { [LABEL]: "C++", [X]: -1.4, [Y]: 0.6, [FAMILY]: "Systems programming" },
  { [LABEL]: "Rust", [X]: -3.2, [Y]: 1.2, [FAMILY]: "Systems programming" },
  { [LABEL]: "Go", [X]: -2.0, [Y]: 2.0, [FAMILY]: "Systems programming" },
  { [LABEL]: "Zig", [X]: -3.6, [Y]: -0.8, [FAMILY]: "Systems programming" },
  { [LABEL]: "Java", [X]: 3.4, [Y]: -2.6, [FAMILY]: "JVM & enterprise" },
  { [LABEL]: "Kotlin", [X]: 4.4, [Y]: -1.8, [FAMILY]: "JVM & enterprise" },
  { [LABEL]: "Scala", [X]: 2.6, [Y]: -3.4, [FAMILY]: "JVM & enterprise" },
  { [LABEL]: "C#", [X]: 5.2, [Y]: -3.0, [FAMILY]: "JVM & enterprise" },
  { [LABEL]: "VB.NET", [X]: 3.8, [Y]: -4.2, [FAMILY]: "JVM & enterprise" },
  { [LABEL]: "Bash", [X]: -4.6, [Y]: 3.8, [FAMILY]: "Scripting & ops" },
  { [LABEL]: "Perl", [X]: -3.8, [Y]: 4.8, [FAMILY]: "Scripting & ops" },
  { [LABEL]: "Lua", [X]: -5.4, [Y]: 4.4, [FAMILY]: "Scripting & ops" },
  { [LABEL]: "PowerShell", [X]: -4.2, [Y]: 5.6, [FAMILY]: "Scripting & ops" },
  { [LABEL]: "Groovy", [X]: -2.8, [Y]: 4.2, [FAMILY]: "Scripting & ops" },
];

// Plot: reads only data and the constants above
const families = [...new Set(data.map((d) => d[FAMILY]))];
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const pad = 1.2;

// The first family is the featured one: a low-opacity halo at its centroid
// gives the chart one focal point. Series order controls z-order, so the
// halo series comes first and stays beneath every text label.
const featured = data.filter((d) => d[FAMILY] === families[0]);
const mean = (rows, key) => rows.reduce((s, d) => s + d[key], 0) / rows.length;
const focusHalo = {
  type: "scatter",
  name: "focus-halo",
  showInLegend: false,
  enableMouseTracking: false,
  dataLabels: { enabled: false },
  data: [{ x: mean(featured, X), y: mean(featured, Y) }],
  marker: {
    enabled: true,
    radius: 130,
    fillColor: "rgba(0, 158, 115, 0.1)",
    lineWidth: 0,
    states: { hover: { enabled: false } },
  },
};

const needsLift = (i) => i === 4 && t.theme === "dark";

const clusterSeries =families.map((family, i) => {
  // Matte red sits close to the WCAG contrast floor on the near-black dark
  // background; a theme-adaptive ink-colored outline lifts it above the floor
  // there. Every other family keeps the page-background outline.
  const outlineColor = needsLift(i) ? t.ink : t.pageBg;
  return {
    type: "scatter",
    name: family,
    color: t.palette[i],
    data: data
      .filter((d) => d[FAMILY] === family)
      .map((d) => ({ name: d[LABEL], x: d[X], y: d[Y] })),
    marker: { enabled: false, states: { hover: { enabled: false } } },
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      allowOverlap: false,
      crop: false,
      overflow: "allow",
      align: "center",
      verticalAlign: "middle",
      style: {
        color: t.palette[i],
        fontSize: "15px",
        fontWeight: "600",
        textOutline: `1px ${outlineColor}`,
      },
    },
  };
});

const series = [focusHalo, ...clusterSeries];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    spacing: [24, 32, 24, 32],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "scatter-text · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: X,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: Math.min(...xs) - pad,
    max: Math.max(...xs) + pad,
    tickInterval: 2,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    lineColor: t.inkSoft,
    tickLength: 0,
    gridLineWidth: 1,
    gridLineColor: t.grid,
  },
  yAxis: {
    title: {
      text: Y,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: Math.min(...ys) - pad,
    max: Math.max(...ys) + pad,
    tickInterval: 2,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    lineColor: t.inkSoft,
    tickLength: 0,
    gridLineWidth: 1,
    gridLineColor: t.grid,
  },
  legend: {
    title: {
      text: FAMILY,
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    // Marker-free scatter series draw no legend symbol, so the color key
    // lives in the legend text itself instead of a swatch.
    useHTML: true,
    labelFormatter: function () {
      const lift = needsLift(this.index - 1)
        ? `;-webkit-text-stroke:0.5px ${t.ink}`
        : "";
      return `<span style="color:${this.color}${lift}">${this.name}</span>`;
    },
    itemStyle: { fontSize: "14px", fontWeight: "600" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: { series: { animation: false } },
  series,
});
