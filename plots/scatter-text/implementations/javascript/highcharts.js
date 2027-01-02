// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "Word";  // role: label
const X = "t-SNE dimension 1";  // role: x
const Y = "t-SNE dimension 2";  // role: y
const FAMILY = "Topic";  // role: extra

// Data: replace this block with your own records, one object per row.
// Synthetic 2D projection (e.g. a t-SNE/UMAP embedding) of everyday words,
// loosely clustered by topic.
const data = [
  { [LABEL]: "pencil", [X]: 1.6, [Y]: 4.8, [FAMILY]: "School" },
  { [LABEL]: "ruler", [X]: 2.6, [Y]: 5.6, [FAMILY]: "School" },
  { [LABEL]: "eraser", [X]: 0.6, [Y]: 5.4, [FAMILY]: "School" },
  { [LABEL]: "notebook", [X]: 3.2, [Y]: 6.6, [FAMILY]: "School" },
  { [LABEL]: "crayon", [X]: 3.6, [Y]: 4.4, [FAMILY]: "School" },
  { [LABEL]: "wave", [X]: 5.8, [Y]: 1.4, [FAMILY]: "Sea" },
  { [LABEL]: "tide", [X]: 6.6, [Y]: 2.4, [FAMILY]: "Sea" },
  { [LABEL]: "reef", [X]: 4.8, [Y]: 0.6, [FAMILY]: "Sea" },
  { [LABEL]: "gull", [X]: 5.4, [Y]: -0.6, [FAMILY]: "Sea" },
  { [LABEL]: "anchor", [X]: 7.2, [Y]: 1.0, [FAMILY]: "Sea" },
  { [LABEL]: "moss", [X]: -2.4, [Y]: -0.4, [FAMILY]: "Forest" },
  { [LABEL]: "fern", [X]: -1.4, [Y]: 0.6, [FAMILY]: "Forest" },
  { [LABEL]: "pine", [X]: -3.2, [Y]: 1.2, [FAMILY]: "Forest" },
  { [LABEL]: "owl", [X]: -2.0, [Y]: 2.0, [FAMILY]: "Forest" },
  { [LABEL]: "mushroom", [X]: -3.6, [Y]: -0.8, [FAMILY]: "Forest" },
  { [LABEL]: "tram", [X]: 3.4, [Y]: -2.6, [FAMILY]: "City" },
  { [LABEL]: "bridge", [X]: 4.4, [Y]: -1.8, [FAMILY]: "City" },
  { [LABEL]: "plaza", [X]: 2.6, [Y]: -3.4, [FAMILY]: "City" },
  { [LABEL]: "tower", [X]: 5.2, [Y]: -3.0, [FAMILY]: "City" },
  { [LABEL]: "market", [X]: 3.8, [Y]: -4.2, [FAMILY]: "City" },
  { [LABEL]: "sofa", [X]: -4.6, [Y]: 3.8, [FAMILY]: "Home" },
  { [LABEL]: "lamp", [X]: -3.8, [Y]: 4.8, [FAMILY]: "Home" },
  { [LABEL]: "carpet", [X]: -5.4, [Y]: 4.4, [FAMILY]: "Home" },
  { [LABEL]: "mirror", [X]: -4.2, [Y]: 5.6, [FAMILY]: "Home" },
  { [LABEL]: "pillow", [X]: -2.8, [Y]: 4.2, [FAMILY]: "Home" },
];

// Plot: reads only data and the constants above
const families = [...new Set(data.map((d) => d[FAMILY]))];
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const pad = 1.2;

const needsLift = (i) => i === 4 && t.theme === "dark";

const clusterSeries = families.map((family, i) => {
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
  series: clusterSeries,
});
