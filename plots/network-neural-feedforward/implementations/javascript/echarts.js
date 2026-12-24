// anyplot.ai
// network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const TYPE_ORDER = ["input", "hidden", "output"]; // layer types in their Imprint palette positions
const MAX_DRAWN = 8; // most circles drawn per column; a wider layer shows half above and half below an ellipsis

// Columns: set these to your data's column names
const LAYER_ORDER = "Layer order"; // role: layer_order
const LAYER_NAME = "Layer"; // role: layer_name
const LAYER_TYPE = "Layer type"; // role: layer_type
const UNITS = "Units"; // role: units
const ACTIVATION = "Activation"; // role: activation

// Data: replace this block with your own records, one object per row
// A basket-completion model for a grocery chain: 40 basket and store features
// in, the probability of the next product department out
const data = [
  { [LAYER_ORDER]: 1, [LAYER_NAME]: "Basket features", [LAYER_TYPE]: "input", [UNITS]: 40, [ACTIVATION]: null },
  { [LAYER_ORDER]: 2, [LAYER_NAME]: "Hidden 1", [LAYER_TYPE]: "hidden", [UNITS]: 256, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 3, [LAYER_NAME]: "Hidden 2", [LAYER_TYPE]: "hidden", [UNITS]: 64, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 4, [LAYER_NAME]: "Hidden 3", [LAYER_TYPE]: "hidden", [UNITS]: 16, [ACTIVATION]: "ReLU" },
  { [LAYER_ORDER]: 5, [LAYER_NAME]: "Department", [LAYER_TYPE]: "output", [UNITS]: 7, [ACTIVATION]: "softmax" },
];

// Plot: reads only data and the constants above
const layers = data
  .filter((d) => d[UNITS] != null && d[LAYER_ORDER] != null)
  .sort((a, b) => a[LAYER_ORDER] - b[LAYER_ORDER]);
const allTypes = [...new Set([...TYPE_ORDER, ...layers.map((d) => d[LAYER_TYPE])])];
const types = allTypes.filter((type) => layers.some((d) => d[LAYER_TYPE] === type));
const typeColor = (type) => t.palette[allTypes.indexOf(type)];
const typeLabel = (type) => `${String(type).charAt(0).toUpperCase()}${String(type).slice(1)} layer`;

// Circle slots per column: every unit, or half above and half below an ellipsis slot
const half = Math.floor(MAX_DRAWN / 2);
const columns = layers.map((layer, col) => {
  const truncated = layer[UNITS] > MAX_DRAWN;
  const drawn = truncated ? 2 * half : Math.round(layer[UNITS]);
  const slots = truncated ? drawn + 1 : drawn;
  const ys = Array.from({ length: slots }, (_, s) => (slots - 1) / 2 - s);
  const circleYs = truncated ? ys.filter((_, s) => s !== half) : ys;
  return { layer, col, truncated, circleYs, ellipsisY: truncated ? ys[half] : null };
});
const maxSlots = Math.max(...columns.map((c) => c.circleYs.length + (c.truncated ? 1 : 0)));
const top = (maxSlots - 1) / 2;
const labelY = -top - 1.1;

const nodes = [];
const nodeIndex = columns.map((c) =>
  c.circleYs.map((y) => {
    nodes.push({
      value: [c.col, y],
      category: types.indexOf(c.layer[LAYER_TYPE]),
      itemStyle: { color: typeColor(c.layer[LAYER_TYPE]) },
    });
    return nodes.length - 1;
  }),
);
const links = columns.slice(0, -1).flatMap((c, i) =>
  nodeIndex[i].flatMap((source) => nodeIndex[i + 1].map((target) => ({ source, target }))),
);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-neural-feedforward · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  legend: {
    top: 66,
    left: "center",
    itemWidth: 18,
    itemHeight: 18,
    itemGap: 36,
    icon: "circle",
    textStyle: { color: t.ink, fontSize: 16 },
    data: types.map(typeLabel),
  },
  grid: { left: 90, right: 90, top: 120, bottom: 20 },
  xAxis: { type: "value", min: -0.5, max: layers.length - 0.5, show: false },
  yAxis: { type: "value", min: labelY - 1.1, max: top + 0.6, show: false },
  series: [
    {
      type: "graph",
      coordinateSystem: "cartesian2d",
      layout: "none",
      z: 2,
      symbol: "circle",
      symbolSize: 40,
      categories: types.map((type) => ({ name: typeLabel(type), itemStyle: { color: typeColor(type) } })),
      itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
      lineStyle: { color: t.inkSoft, width: 1.2, opacity: 0.28, curveness: 0 },
      emphasis: { focus: "adjacency", blurScope: "series", lineStyle: { width: 2.5, opacity: 0.8 } },
      label: { show: false },
      data: nodes,
      links,
    },
    // One ellipsis series per layer type, named like its legend entry, so a legend click hides them with their circles
    ...types.map((type) => ({
      type: "scatter",
      name: typeLabel(type),
      z: 3,
      itemStyle: { color: typeColor(type), opacity: 1 },
      symbolSize: 0,
      silent: true,
      label: {
        show: true,
        formatter: "⋮",
        color: t.inkSoft,
        fontSize: 44,
        fontWeight: "bold",
      },
      data: columns.filter((c) => c.truncated && c.layer[LAYER_TYPE] === type).map((c) => [c.col, c.ellipsisY]),
    })),
    {
      type: "scatter",
      name: "layer labels",
      z: 3,
      symbolSize: 0,
      silent: true,
      label: {
        show: true,
        position: "inside",
        formatter: (p) => {
          const layer = columns[p.dataIndex].layer;
          const units = `${Number(layer[UNITS]).toLocaleString("en-US")} units`;
          const act = layer[ACTIVATION] ? `\n{act|${layer[ACTIVATION]}}` : "\n{act|no activation}";
          return `{name|${layer[LAYER_NAME]}}\n{units|${units}}${act}`;
        },
        rich: {
          name: { color: t.ink, fontSize: 18, fontWeight: "bold", lineHeight: 28 },
          units: { color: t.ink, fontSize: 16, lineHeight: 24 },
          act: { color: t.inkSoft, fontSize: 15, fontStyle: "italic", lineHeight: 24 },
        },
      },
      data: columns.map((c) => [c.col, labelY]),
    },
  ],
});
