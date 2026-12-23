// anyplot.ai
// network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MAX_DRAWN = 10; // a wider layer draws half of these above and half below a vertical ellipsis

// Columns: set these to your data's column names
const ORDER = "Layer order"; // role: layer_order
const NAME = "Layer"; // role: layer_name
const TYPE = "Layer type"; // role: layer_type
const UNITS = "Units"; // role: units
const ACTIVATION = "Activation"; // role: activation

// Data: replace this block with your own records, one object per row
// A transit classifier: 64 phase-folded light-curve bins in, planet / eclipsing binary / noise out
const data = [
  { [ORDER]: 1, [NAME]: "Light curve", [TYPE]: "input", [UNITS]: 64, [ACTIVATION]: null },
  { [ORDER]: 2, [NAME]: "Hidden 1", [TYPE]: "hidden", [UNITS]: 32, [ACTIVATION]: "ReLU" },
  { [ORDER]: 3, [NAME]: "Hidden 2", [TYPE]: "hidden", [UNITS]: 16, [ACTIVATION]: "ReLU" },
  { [ORDER]: 4, [NAME]: "Hidden 3", [TYPE]: "hidden", [UNITS]: 8, [ACTIVATION]: "tanh" },
  { [ORDER]: 5, [NAME]: "Transit class", [TYPE]: "output", [UNITS]: 3, [ACTIVATION]: "softmax" },
];

// Plot: reads only data and the constants above
const layers = data.filter((d) => Number.isFinite(d[UNITS])).sort((a, b) => a[ORDER] - b[ORDER]);
const types = [...new Set(layers.map((d) => d[TYPE]))];
const half = Math.floor(MAX_DRAWN / 2);

// Drawn units per layer: each keeps its true unit index; a truncated layer gets a gap slot for the ellipsis
const columns = layers.map((layer, x) => {
  const n = layer[UNITS];
  const truncated = n > MAX_DRAWN;
  const indices = truncated
    ? [...Array.from({ length: half }, (_, i) => i + 1), ...Array.from({ length: half }, (_, i) => n - half + i + 1)]
    : Array.from({ length: n }, (_, i) => i + 1);
  const slots = indices.length + (truncated ? 1 : 0);
  const top = (slots - 1) / 2;
  const units = indices.map((unit, j) => ({ x, y: top - (truncated && j >= half ? j + 1 : j), unit }));
  return { layer, x, truncated, units, top };
});

const maxTop = Math.max(...columns.map((c) => c.top));
const radius = Math.max(6, Math.min(20, 330 / (2 * maxTop + 2)));

// Every drawn unit to every drawn unit of the next layer, as one null-separated path
const links = columns.slice(0, -1).flatMap((c, i) =>
  c.units.flatMap((a) => columns[i + 1].units.flatMap((b) => [[a.x, a.y], [b.x, b.y], null]))
);

const typeLabel = (type) => (type == null ? "Untyped layer" : `${type.charAt(0).toUpperCase()}${type.slice(1)} layer`);
const unitWord = (n) => `${n.toLocaleString("en-US")} ${n === 1 ? "unit" : "units"}`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 40, 20, 40],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "network-neural-feedforward · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Exoplanet transit classifier: phase-folded light curve in, transit class out",
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: { visible: false, min: -0.35, max: columns.length - 0.65 },
  yAxis: { visible: false, min: -maxTop - 0.8, max: maxTop + 2.4, startOnTick: false, endOnTick: false },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "15px", fontWeight: "500" },
    itemHoverStyle: { color: t.ink },
    symbolHeight: 16,
    itemDistance: 36,
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
  },
  plotOptions: {
    series: { animation: false, cropThreshold: Infinity, turboThreshold: 0 },
    scatter: {
      marker: { symbol: "circle", radius, lineColor: t.pageBg, lineWidth: 2.5 },
      states: { inactive: { opacity: 1 } },
    },
  },
  series: [
    {
      type: "line",
      name: "Weights",
      data: links,
      color: t.inkSoft,
      opacity: 0.32,
      lineWidth: 0.8,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 0,
    },
    ...types.map((type, k) => ({
      type: "scatter",
      name: typeLabel(type),
      color: t.palette[k],
      zIndex: 2,
      data: columns
        .filter((c) => c.layer[TYPE] === type)
        .flatMap((c) => c.units.map((u) => ({ x: u.x, y: u.y, layer: c.layer[NAME], unit: u.unit, total: c.layer[UNITS] }))),
      tooltip: {
        headerFormat: "",
        pointFormat: "<b>{point.layer}</b><br>unit {point.unit} of {point.total}",
      },
    })),
    {
      type: "scatter",
      name: "Omitted units",
      showInLegend: false,
      enableMouseTracking: false,
      zIndex: 3,
      marker: { enabled: false },
      data: columns.filter((c) => c.truncated).map((c) => ({ x: c.x, y: c.top - half })),
      dataLabels: {
        enabled: true,
        format: "⋮",
        verticalAlign: "middle",
        y: 0,
        style: { color: t.inkSoft, fontSize: "34px", fontWeight: "700", textOutline: "none" },
      },
    },
    {
      type: "scatter",
      name: "Layer labels",
      showInLegend: false,
      enableMouseTracking: false,
      zIndex: 3,
      marker: { enabled: false },
      data: columns.map((c) => ({
        x: c.x,
        y: maxTop + 1.1,
        label:
          `<span style="font-size:17px;font-weight:700;fill:${t.ink}">${c.layer[NAME] ?? ""}</span><br>` +
          `<span style="font-size:14px;fill:${t.inkSoft}">${unitWord(c.layer[UNITS])}` +
          (c.layer[ACTIVATION] ? ` · ${c.layer[ACTIVATION]}` : "") +
          "</span>",
      })),
      dataLabels: {
        enabled: true,
        format: "{point.label}",
        verticalAlign: "middle",
        y: 0,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        style: { textOutline: "none", textAlign: "center", fontWeight: "400" },
      },
    },
  ],
});
