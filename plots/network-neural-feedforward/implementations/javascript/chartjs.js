// anyplot.ai
// network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MAX_DRAWN = 10; // a layer wider than this is drawn as circles above and below an ellipsis
const EDGE_DRAWN = 4; // circles drawn above and below the ellipsis of a wide layer

// Columns: set these to your data's column names
const LAYER_ORDER = "Layer order"; // role: layer_order
const LAYER_NAME = "Layer"; // role: layer_name
const LAYER_TYPE = "Layer type"; // role: layer_type
const UNITS = "Units"; // role: units
const ACTIVATION = "Activation"; // role: activation

// Data: replace this block with your own records, one object per row
// A classifier that rates a building's energy class (A to G) from 18 survey features
const data = [
  { [LAYER_ORDER]: 1, [LAYER_NAME]: "Building features", [LAYER_TYPE]: "input", [UNITS]: 18, [ACTIVATION]: null },
  { [LAYER_ORDER]: 2, [LAYER_NAME]: "Hidden 1", [LAYER_TYPE]: "hidden", [UNITS]: 64, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 3, [LAYER_NAME]: "Hidden 2", [LAYER_TYPE]: "hidden", [UNITS]: 32, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 4, [LAYER_NAME]: "Hidden 3", [LAYER_TYPE]: "hidden", [UNITS]: 16, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 5, [LAYER_NAME]: "Energy class", [LAYER_TYPE]: "output", [UNITS]: 7, [ACTIVATION]: "softmax" },
];

// Plot: reads only data and the constants above
const layers = [...data].sort((a, b) => (a[LAYER_ORDER] ?? Infinity) - (b[LAYER_ORDER] ?? Infinity));
const types = [...new Set(layers.map((d) => d[LAYER_TYPE]))];
const typeColor = Object.fromEntries(types.map((type, i) => [type, t.palette[i]]));

// Slot layout per column: circles, plus one slot for the ellipsis where a layer is too wide
const columns = layers.map((d, x) => {
  const units = Number.isFinite(d[UNITS]) ? Math.max(0, Math.round(d[UNITS])) : 0;
  const wide = units > MAX_DRAWN;
  const slots = wide ? 2 * EDGE_DRAWN + 1 : units;
  const top = (slots - 1) / 2;
  const ys = wide
    ? [...Array(EDGE_DRAWN).keys()].map((k) => top - k).concat([...Array(EDGE_DRAWN).keys()].map((k) => -top + EDGE_DRAWN - 1 - k))
    : [...Array(units).keys()].map((k) => top - k);
  return { x, layer: d, ys, wide };
});
const halfSpan = Math.max(1, ...columns.map((c) => Math.max(0, ...c.ys.map(Math.abs))));

// Links: every drawn circle to every drawn circle of the next layer, one polyline broken by gaps
const linkSegments = columns.slice(0, -1).flatMap((c, i) =>
  c.ys.flatMap((y0) => columns[i + 1].ys.map((y1) => ({ from: c, to: columns[i + 1], y0, y1 }))),
);
const linkCount = linkSegments.length;
const isShown = (c, hidden) => !hidden.has(c.layer[LAYER_TYPE]);
const linkPoints = (hidden) =>
  linkSegments
    .filter((s) => isShown(s.from, hidden) && isShown(s.to, hidden))
    .flatMap((s) => [{ x: s.from.x, y: s.y0 }, { x: s.to.x, y: s.y1 }, { x: s.to.x, y: null }]);

const ellipsisPoints = (hidden) =>
  columns
    .filter((c) => c.wide && isShown(c, hidden))
    .flatMap((c) => [-0.28, 0, 0.28].map((dy) => ({ x: c.x, y: dy })));

const weights = layers
  .slice(0, -1)
  .reduce((sum, d, i) => sum + (d[UNITS] ?? 0) * (layers[i + 1][UNITS] ?? 0), 0);

const typeLabel = (type) => `${String(type).charAt(0).toUpperCase()}${String(type).slice(1)} layer`;

const nodeDatasets = types.map((type) => ({
  type: "scatter",
  label: typeLabel(type),
  data: columns.filter((c) => c.layer[LAYER_TYPE] === type).flatMap((c) => c.ys.map((y) => ({ x: c.x, y }))),
  backgroundColor: typeColor[type],
  borderColor: t.pageBg,
  borderWidth: 2.5,
  pointRadius: 19,
  pointHoverRadius: 22,
  order: 1,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "links",
        data: linkPoints(new Set()),
        showLine: true,
        spanGaps: false,
        borderColor: t.ink + "2E",
        borderWidth: 1.1,
        pointRadius: 0,
        pointHoverRadius: 0,
        order: 3,
      },
      {
        label: "ellipsis",
        data: ellipsisPoints(new Set()),
        backgroundColor: t.inkSoft,
        borderWidth: 0,
        pointRadius: 4.5,
        pointHoverRadius: 4.5,
        order: 2,
      },
      ...nodeDatasets,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 30, right: 30, top: 10, bottom: 16 } },
    plugins: {
      title: {
        display: true,
        text: "network-neural-feedforward · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 8, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `${layers.length - 1} fully connected layers · ${weights.toLocaleString("en-US")} weights without biases · ${linkCount} links drawn`,
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 10 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 14,
          boxHeight: 14,
          padding: 24,
          filter: (item) => item.datasetIndex >= 2,
        },
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          chart.setDatasetVisibility(item.datasetIndex, !chart.isDatasetVisible(item.datasetIndex));
          const hidden = new Set(types.filter((_, i) => !chart.isDatasetVisible(i + 2)));
          chart.data.datasets[0].data = linkPoints(hidden);
          chart.data.datasets[1].data = ellipsisPoints(hidden);
          chart.update();
        },
      },
      tooltip: {
        filter: (item) => item.datasetIndex >= 2,
        callbacks: {
          label: (ctx) => {
            const layer = columns[ctx.raw.x].layer;
            return `${layer[LAYER_NAME]}: ${layer[UNITS] ?? "n/a"} units${layer[ACTIVATION] ? `, ${layer[ACTIVATION]}` : ""}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.45,
        max: columns.length - 0.55,
        afterBuildTicks: (axis) => {
          axis.ticks = columns.map((c) => ({ value: c.x }));
        },
        ticks: {
          color: t.ink,
          font: { size: 16 },
          padding: 10,
          callback: (value) => {
            const layer = columns[value]?.layer;
            if (!layer) return "";
            const units = Number.isFinite(layer[UNITS]) ? `${layer[UNITS].toLocaleString("en-US")} units` : "units n/a";
            return [layer[LAYER_NAME], units, layer[ACTIVATION] || "—"];
          },
        },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: -halfSpan - 0.7,
        max: halfSpan + 0.7,
        display: false,
      },
    },
  },
});
