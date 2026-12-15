// anyplot.ai
// spc-xbar-r: Statistical Process Control Chart (X-bar/R)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SAMPLE = "Sample number";  // role: sample_id
const MEAN = "Subgroup mean (mm)";  // role: sample_mean
const RANGE = "Subgroup range (mm)";  // role: sample_range
const CENTER = "X-bar center (mm)";  // role: center_line
const UCL = "X-bar UCL (mm)";  // role: ucl
const LCL = "X-bar LCL (mm)";  // role: lcl
const UWL = "X-bar upper warning (mm)";  // role: upper_warning
const LWL = "X-bar lower warning (mm)";  // role: lower_warning

// Data: 28 subgroups of n=5 shaft diameters (target 25.00 mm, sigma 0.06 mm), seeded LCG + polar Box-Muller
const data = (() => {
  let seed = 42;
  const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 0x100000000; };
  let spare = null;
  const randN = () => {
    if (spare !== null) { const s = spare; spare = null; return s; }
    let u, v, r;
    do { u = rand() * 2 - 1; v = rand() * 2 - 1; r = u * u + v * v; } while (r >= 1 || r === 0);
    const c = Math.sqrt(-2 * Math.log(r) / r);
    spare = v * c;
    return u * c;
  };
  const rows = [];
  for (let i = 0; i < 28; i++) {
    // Sample 25 has tooling wear (wider spread); samples 10-12 drift, sample 20 spikes
    const sigma = i === 24 ? 0.24 : 0.06;
    const shift = i >= 9 && i <= 11 ? 0.22 : i === 19 ? 0.3 : 0;
    const sub = Array.from({ length: 5 }, () => 25 + shift + randN() * sigma);
    rows.push({
      [SAMPLE]: i + 1,
      [MEAN]: sub.reduce((a, b) => a + b, 0) / sub.length,
      [RANGE]: Math.max(...sub) - Math.min(...sub),
    });
  }
  // X-bar limits: X-bar-bar +/- A2*R-bar (A2 = 0.577 for n=5), warning limits at two thirds of that
  const xbb = rows.reduce((a, r) => a + r[MEAN], 0) / rows.length;
  const rb = rows.reduce((a, r) => a + r[RANGE], 0) / rows.length;
  const A2 = 0.577;
  return rows.map((r) => ({
    ...r,
    [CENTER]: xbb,
    [UCL]: xbb + A2 * rb,
    [LCL]: xbb - A2 * rb,
    [UWL]: xbb + (2 / 3) * A2 * rb,
    [LWL]: xbb - (2 / 3) * A2 * rb,
  }));
})();

// Plot: control limits from the data with the n=5 constants A2, D3, D4
const D3 = 0, D4 = 2.115;  // n=5 range-chart constants
const OOC = "#AE3030";  // Imprint semantic red: control limits and signals
const n = data.length;
const xbb = data[0][CENTER];
const xUCL = data[0][UCL];
const xLCL = data[0][LCL];
const xUWL = data[0][UWL];
const xLWL = data[0][LWL];
const rb = data.reduce((a, d) => a + d[RANGE], 0) / n;
const rUCL = D4 * rb;
const rLCL = D3 * rb;
const rUWL = rb + (2 / 3) * (rUCL - rb);

const flat = (v) => Array(n).fill(v);
const points = (key, lo, hi) => data.map((d) => ({
  y: d[key],
  marker: d[key] > hi || d[key] < lo
    ? { symbol: "circle", radius: 8, fillColor: OOC, lineWidth: 2, lineColor: OOC }
    : { symbol: "circle", radius: 4, fillColor: t.palette[0] },
}));
const axisTitle = { style: { color: t.inkSoft, fontSize: "16px" } };
const yAxisBase = {
  labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.2f}" },
  gridLineColor: t.grid, lineColor: t.inkSoft, tickColor: t.inkSoft, offset: 0,
};
const aux = (name, y, color, dash, width, yAxis, legendIndex) => ({
  name, type: "line", data: flat(y), color, dashStyle: dash, lineWidth: width, yAxis,
  marker: { enabled: false }, enableMouseTracking: false,
  ...(legendIndex === undefined ? { showInLegend: false } : { legendIndex }),
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
    marginTop: 60, marginBottom: 110, marginLeft: 100, marginRight: 50,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "spc-xbar-r · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Shaft diameter (mm), CNC machining process | ${n} subgroups, n=5`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: data.map((d) => String(d[SAMPLE])),
    lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, step: 2 },
    title: { text: SAMPLE, ...axisTitle },
  },
  yAxis: [
    { ...yAxisBase, title: { text: MEAN, ...axisTitle }, top: "0%", height: "46%" },
    { ...yAxisBase, title: { text: RANGE, ...axisTitle }, top: "54%", height: "46%", min: 0, startOnTick: false, minPadding: 0 },
  ],
  legend: {
    enabled: true, layout: "horizontal", verticalAlign: "bottom", align: "center",
    itemStyle: { color: t.inkSoft, fontSize: "14px" }, itemHoverStyle: { color: t.ink },
    symbolWidth: 28, margin: 16,
  },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, lineWidth: 2, states: { hover: { lineWidthPlus: 0 } } } },
  series: [
    // X-bar panel
    {
      name: "Subgroup mean", type: "line", data: points(MEAN, xLCL, xUCL), color: t.palette[0],
      yAxis: 0, zIndex: 3, legendIndex: 0, enableMouseTracking: false,
    },
    aux("Center line (X̄̄, R̄)", xbb, t.palette[2], "Solid", 3, 0, 1),
    aux("UCL / LCL (±3σ)", xUCL, OOC, "Dash", 1.5, 0, 2),
    aux("LCL", xLCL, OOC, "Dash", 1.5, 0),
    aux("Warning (±2σ)", xUWL, "#DDCC77", "ShortDash", 1.5, 0, 3),
    {
      name: "Out of control", type: "line", data: [], yAxis: 0, legendIndex: 4, lineWidth: 0,
      marker: { enabled: true, symbol: "circle", radius: 8, fillColor: OOC, lineWidth: 2, lineColor: OOC },
      enableMouseTracking: false,
    },
    aux("LWL", xLWL, "#DDCC77", "ShortDash", 1.5, 0),
    // R panel
    {
      name: "Subgroup range", type: "line", data: points(RANGE, rLCL, rUCL), color: t.palette[0],
      yAxis: 1, zIndex: 3, showInLegend: false, enableMouseTracking: false,
    },
    aux("R̄", rb, t.palette[2], "Solid", 3, 1),
    aux("UCL (R)", rUCL, OOC, "Dash", 1.5, 1),
    aux("LCL (R)", rLCL, OOC, "Dash", 1.5, 1),
    aux("Warning (R)", rUWL, "#DDCC77", "ShortDash", 1.5, 1),
  ],
});
