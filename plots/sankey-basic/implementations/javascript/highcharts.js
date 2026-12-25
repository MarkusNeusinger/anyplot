// anyplot.ai
// sankey-basic: Basic Sankey Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

// The core bundle has no `sankey` module, so the diagram is built from core
// series only: every ribbon is a stacked `area` pair (a transparent base that
// follows the bezier path, plus a band of constant thickness = flow value) and
// every node bar is a stacked `column`. Axis units are TWh, so widths and bar
// heights share one scale.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const VALUE = "Flow (TWh)"; // role: value

// Data: primary energy sources routed to end-use sectors, one row per flow
const data = [
  { [SOURCE]: "Solar & Wind", [TARGET]: "Residential", [VALUE]: 90 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Commercial", [VALUE]: 50 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Industrial", [VALUE]: 30 },
  { [SOURCE]: "Solar & Wind", [TARGET]: "Transportation", [VALUE]: 20 },
  { [SOURCE]: "Coal", [TARGET]: "Residential", [VALUE]: 40 },
  { [SOURCE]: "Coal", [TARGET]: "Commercial", [VALUE]: 30 },
  { [SOURCE]: "Coal", [TARGET]: "Industrial", [VALUE]: 120 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Residential", [VALUE]: 90 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Commercial", [VALUE]: 60 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Industrial", [VALUE]: 70 },
  { [SOURCE]: "Natural Gas", [TARGET]: "Transportation", [VALUE]: 20 },
  { [SOURCE]: "Nuclear", [TARGET]: "Residential", [VALUE]: 60 },
  { [SOURCE]: "Nuclear", [TARGET]: "Commercial", [VALUE]: 40 },
  { [SOURCE]: "Nuclear", [TARGET]: "Industrial", [VALUE]: 40 },
];

// Plot: reads only data and the constants above
// Rows without a value or that loop back to their own node draw nothing.
const links = data.filter((d) => d[VALUE] != null && d[VALUE] > 0 && d[SOURCE] !== d[TARGET]);
const sources = [...new Set(links.map((d) => d[SOURCE]))];
const sinks = [...new Set(links.map((d) => d[TARGET]))];
const columns = [sources, sinks];

// Sources get distinct Imprint hues (also the color of every link leaving
// them); sinks stay neutral ink since they aggregate several source colors.
const sourceColor = Object.fromEntries(sources.map((id, i) => [id, t.palette[i % t.palette.length]]));

const totalFor = (id) =>
  Math.max(
    links.filter((d) => d[SOURCE] === id).reduce((sum, d) => sum + d[VALUE], 0),
    links.filter((d) => d[TARGET] === id).reduce((sum, d) => sum + d[VALUE], 0),
  );

// Layout in axis units (TWh): nodes stack down each column with a fixed gap.
const colTotals = columns.map((ids) => ids.reduce((sum, id) => sum + totalFor(id), 0));
const gap = Math.max(...colTotals) * 0.045;
const axisMax = Math.max(...columns.map((ids, c) => colTotals[c] + (ids.length - 1) * gap));

const nodeById = {};
columns.forEach((ids, col) => {
  let cursor = 0;
  ids.forEach((id, k) => {
    const value = totalFor(id);
    nodeById[id] = { id, col, k, value, outCursor: cursor, inCursor: cursor };
    cursor += value + gap;
  });
});

// Ribbon centre line: a cubic bezier with horizontal tangents at both ends,
// sampled so that x ascends (a requirement of area series).
const STEPS = 40;
const curve = (y0, y1) =>
  Array.from({ length: STEPS + 1 }, (_, i) => {
    const s = i / STEPS;
    return [1.5 * s * (1 - s) + s ** 3, y0 + (y1 - y0) * (3 * s ** 2 - 2 * s ** 3)];
  });

const edge = t.ink + "2E"; // faint ink edge keeps translucent ribbons separable
const ribbonSeries = links.flatMap((d, i) => {
  const src = nodeById[d[SOURCE]];
  const tgt = nodeById[d[TARGET]];
  const y0 = src.outCursor;
  const y1 = tgt.inCursor;
  src.outCursor += d[VALUE];
  tgt.inCursor += d[VALUE];
  const base = curve(y0, y1);
  return [
    {
      type: "area",
      stack: `ribbon${i}`,
      data: base,
      fillColor: "transparent",
      color: edge,
      lineWidth: 0.75,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "area",
      stack: `ribbon${i}`,
      name: `${d[SOURCE]} → ${d[TARGET]}`,
      data: base.map(([x]) => [x, d[VALUE]]),
      color: sourceColor[d[SOURCE]],
      fillOpacity: 0.55,
      lineColor: edge,
      lineWidth: 0.75,
      trackByArea: true,
      // Only the area under the pointer counts: no nearest-ribbon tooltip in the gaps.
      stickyTracking: false,
      states: { hover: { fillOpacity: 0.9, lineWidthPlus: 0 } },
      showInLegend: false,
    },
  ];
});

// Node bars: series k holds the k-th node of each column, preceded by a
// transparent gap series, so the columns stack from the top of the axis.
const maxNodes = Math.max(...columns.map((ids) => ids.length));
const nodeSeries = Array.from({ length: maxNodes }, (_, k) => k).flatMap((k) => {
  const nodes = columns.map((ids, col) => ({ col, id: ids[k] })).filter((n) => n.id);
  const label = (n) => ({
    align: n.col === 0 ? "right" : "left",
    x: n.col === 0 ? -32 : 32,
    format: `${n.id} · ${nodeById[n.id].value} TWh`,
  });
  const bars = {
    type: "column",
    name: `node ${k}`,
    data: nodes.map((n) => ({
      x: n.col,
      y: nodeById[n.id].value,
      color: n.col === 0 ? sourceColor[n.id] : t.ink,
      name: n.id,
      dataLabels: label(n),
    })),
    enableMouseTracking: false,
    showInLegend: false,
  };
  const spacer = {
    type: "column",
    name: `gap ${k}`,
    data: nodes.filter((n) => n.id && k > 0).map((n) => ({ x: n.col, y: gap })),
    color: "transparent",
    enableMouseTracking: false,
    showInLegend: false,
    dataLabels: { enabled: false },
  };
  return k > 0 ? [spacer, bars] : [bars];
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 110,
    marginBottom: 40,
    marginLeft: 190,
    marginRight: 190,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "sankey-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Primary energy sources routed to end-use sectors (TWh) — ribbon width ∝ flow, coloured by source",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: -0.02, max: 1.02, startOnTick: false, endOnTick: false },
  yAxis: {
    visible: false,
    reversed: true,
    reversedStacks: false,
    min: 0,
    max: axisMax,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormat: "{series.name}: <b>{point.y} TWh</b>",
    followPointer: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
  },
  plotOptions: {
    series: {
      animation: false,
      stacking: "normal",
      marker: { enabled: false },
      states: { inactive: { opacity: 0.25 } },
    },
    column: {
      pointWidth: 22,
      borderWidth: 0,
      borderRadius: 2,
      zIndex: 3,
      // Bars and their names stay at full strength while the other ribbons fade.
      states: { inactive: { opacity: 1 } },
      dataLabels: {
        enabled: true,
        inside: true,
        verticalAlign: "middle",
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" },
      },
    },
    area: { zIndex: 1 },
  },
  series: [...ribbonSeries, ...nodeSeries],
});

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
