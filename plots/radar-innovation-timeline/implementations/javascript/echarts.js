// anyplot.ai
// radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const NAME = "name"; // role: name
const RING = "ring"; // role: ring
const SECTOR = "sector"; // role: sector

// Constants
const SEED = 42;
const SWEEP = 270; // three-quarter circle; the remaining 90° carries the ring labels
const SYMBOLS = ["circle", "diamond", "triangle", "roundRect"];
// Two items get a small visual accent (bigger halo-bordered marker + bold label)
const HIGHLIGHTS = new Set(["AI Agents", "Post-Quantum Crypto"]);

// Data: replace this block with your own records, one object per row
const data = [
  { [NAME]: "LLM Fine-Tuning", [SECTOR]: "AI & ML", [RING]: "Adopt" },
  { [NAME]: "Vector Databases", [SECTOR]: "AI & ML", [RING]: "Adopt" },
  { [NAME]: "RAG Pipelines", [SECTOR]: "AI & ML", [RING]: "Trial" },
  { [NAME]: "AI Agents", [SECTOR]: "AI & ML", [RING]: "Trial" },
  { [NAME]: "Multimodal Models", [SECTOR]: "AI & ML", [RING]: "Assess" },
  { [NAME]: "Synthetic Data Gen", [SECTOR]: "AI & ML", [RING]: "Hold" },
  { [NAME]: "Streaming ETL", [SECTOR]: "Data Platforms", [RING]: "Adopt" },
  { [NAME]: "Data Mesh", [SECTOR]: "Data Platforms", [RING]: "Trial" },
  { [NAME]: "Feature Stores", [SECTOR]: "Data Platforms", [RING]: "Trial" },
  { [NAME]: "Lakehouse Design", [SECTOR]: "Data Platforms", [RING]: "Assess" },
  { [NAME]: "Graph Databases", [SECTOR]: "Data Platforms", [RING]: "Assess" },
  { [NAME]: "Data Contracts", [SECTOR]: "Data Platforms", [RING]: "Hold" },
  { [NAME]: "Kubernetes Autoscaling", [SECTOR]: "Cloud Infrastructure", [RING]: "Adopt" },
  { [NAME]: "Serverless Functions", [SECTOR]: "Cloud Infrastructure", [RING]: "Adopt" },
  { [NAME]: "Service Mesh", [SECTOR]: "Cloud Infrastructure", [RING]: "Trial" },
  { [NAME]: "Edge Computing", [SECTOR]: "Cloud Infrastructure", [RING]: "Assess" },
  { [NAME]: "WASM Runtimes", [SECTOR]: "Cloud Infrastructure", [RING]: "Hold" },
  { [NAME]: "Confidential Compute", [SECTOR]: "Cloud Infrastructure", [RING]: "Hold" },
  { [NAME]: "Zero Trust Network", [SECTOR]: "Security", [RING]: "Adopt" },
  { [NAME]: "SBOM Tooling", [SECTOR]: "Security", [RING]: "Trial" },
  { [NAME]: "Passwordless Auth", [SECTOR]: "Security", [RING]: "Trial" },
  { [NAME]: "Post-Quantum Crypto", [SECTOR]: "Security", [RING]: "Assess" },
  { [NAME]: "AI Threat Detection", [SECTOR]: "Security", [RING]: "Assess" },
  { [NAME]: "Homomorphic Encryption", [SECTOR]: "Security", [RING]: "Hold" },
];

// Plot: reads only data and the constants above
// Rings (inner = nearest horizon) and sectors keep their order of appearance
const RINGS = [...new Set(data.map((d) => d[RING]))];
const SECTORS = [...new Set(data.map((d) => d[SECTOR]))];
const SECTOR_WIDTH = SWEEP / SECTORS.length;

// Deterministic PRNG (LCG) so radial jitter is reproducible
let seed = SEED;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Angular layout: items spread evenly inside their sector, radius inside their ring
const groups = new Map();
data.forEach((d) => {
  const key = `${d[SECTOR]}|${d[RING]}`;
  if (!groups.has(key)) groups.set(key, []);
  groups.get(key).push(d);
});

const ITEMS = data.map((d) => {
  const siblings = groups.get(`${d[SECTOR]}|${d[RING]}`);
  const pos = siblings.indexOf(d);
  const n = siblings.length;
  const margin = SECTOR_WIDTH * 0.3;
  const usable = SECTOR_WIDTH - margin * 2;
  const spread = n === 1 ? usable / 2 : (pos / (n - 1)) * usable;
  return {
    name: d[NAME],
    sector: d[SECTOR],
    ring: d[RING],
    angle: SECTORS.indexOf(d[SECTOR]) * SECTOR_WIDTH + margin + spread,
    // neighbours alternate between the inner and outer band of the ring so their labels stack apart
    radius: RINGS.indexOf(d[RING]) + 0.27 + (pos % 2) * 0.4 + rand() * 0.06, // clear of ring boundaries
  };
});

// --- Polar geometry, shared between the ECharts polar grid and the manual --
// --- pixel math used to place the sector/ring text labels ------------------
const CENTER_X = size.width * 0.5;
const CENTER_Y = size.height * 0.53;
const OUTER_R = Math.min(size.width, size.height) * 0.385;
const INNER_R = OUTER_R * 0.13;

function polarPoint(radiusValue, angleValue) {
  const std = ((90 - angleValue) * Math.PI) / 180;
  const r = INNER_R + (radiusValue / RINGS.length) * (OUTER_R - INNER_R);
  return [CENTER_X + r * Math.cos(std), CENTER_Y - r * Math.sin(std)];
}

// labels point outward from the ring/sector they belong to instead of all
// defaulting to one side, so they stay legible around the full sweep
function outwardLabelPosition(angleValue) {
  const std = ((90 - angleValue) * Math.PI) / 180;
  const dx = Math.cos(std);
  const dy = Math.sin(std);
  if (Math.abs(dx) > Math.abs(dy)) return dx >= 0 ? "right" : "left";
  return dy >= 0 ? "top" : "bottom";
}

// text-graphic labels near the canvas edge must anchor away from that edge
// (not centered on it) or long names clip past the frame
function edgeSafeAlign(angleValue) {
  const std = ((90 - angleValue) * Math.PI) / 180;
  const dx = Math.cos(std);
  const dy = Math.sin(std);
  return {
    textAlign: dx > 0.25 ? "right" : dx < -0.25 ? "left" : "center",
    textVerticalAlign: dy > 0.25 ? "top" : dy < -0.25 ? "bottom" : "middle",
  };
}

// --- Ring bands over the SWEEP only, fading from the near-term core outward -
const inkRgb = t.theme === "light" ? "26,26,23" : "240,239,232";
const ringStep = (OUTER_R - INNER_R) / RINGS.length;
const ringBands = RINGS.map((ring, i) => ({
  type: "sector",
  z: 0,
  shape: {
    cx: CENTER_X,
    cy: CENTER_Y,
    r0: INNER_R + i * ringStep,
    r: INNER_R + (i + 1) * ringStep,
    startAngle: -Math.PI / 2,
    endAngle: ((SWEEP - 90) * Math.PI) / 180,
    clockwise: true,
  },
  style: {
    fill: `rgba(${inkRgb},${0.16 - (0.125 * i) / Math.max(1, RINGS.length - 1)})`,
    stroke: t.grid,
    lineWidth: 1.5,
  },
}));

// --- Radial dividers at every sector edge ----------------------------------
const dividers = Array.from({ length: SECTORS.length + 1 }, (_, i) => {
  const [x1, y1] = polarPoint(0, i * SECTOR_WIDTH);
  const [x2, y2] = polarPoint(RINGS.length, i * SECTOR_WIDTH);
  return { type: "line", z: 1, shape: { x1, y1, x2, y2 }, style: { stroke: t.inkSoft, lineWidth: 1.5, opacity: 0.6 } };
});

// --- Sector header + ring labels, placed via graphic elements so they can --
// --- sit beyond the axis's own radius domain and read outward -------------
const sectorLabels = SECTORS.map((sector, i) => {
  const angle = i * SECTOR_WIDTH + SECTOR_WIDTH / 2;
  const [x, y] = polarPoint(RINGS.length + 0.55, angle);
  return {
    type: "text",
    x,
    y,
    style: {
      text: sector,
      fill: t.palette[i],
      fontSize: 17,
      fontWeight: 600,
      ...edgeSafeAlign(angle),
    },
  };
});

const ringLabels = RINGS.map((ring, i) => {
  const [x, y] = polarPoint(i + 0.5, 0); // beside the first divider, in the open quarter
  return {
    type: "text",
    x: x - 44,
    y,
    style: {
      text: ring,
      fill: t.inkSoft,
      fontSize: 13,
      fontStyle: "italic",
      textAlign: "right",
      textVerticalAlign: "middle",
    },
  };
});

// --- One series per sector so color + legend map 1:1 to the category -------
const series = SECTORS.map((sector, i) => ({
  name: sector,
  type: "scatter",
  coordinateSystem: "polar",
  symbol: SYMBOLS[i % SYMBOLS.length],
  symbolSize: 24,
  itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
  label: {
    show: true,
    formatter: (p) => p.data.name,
    distance: 9,
    fontSize: 14,
    color: t.inkSoft,
  },
  labelLayout: { hideOverlap: true },
  data: ITEMS.filter((item) => item.sector === sector).map((item) => {
    const highlighted = HIGHLIGHTS.has(item.name);
    return {
      name: item.name,
      value: [item.radius, item.angle],
      symbolSize: highlighted ? 32 : 24,
      itemStyle: highlighted
        ? { borderWidth: 3, shadowBlur: 14, shadowColor: t.palette[i] }
        : undefined,
      label: {
        position: outwardLabelPosition(item.angle),
        fontWeight: highlighted ? 700 : 400,
        fontSize: highlighted ? 15 : 14,
      },
    };
  }),
}));

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "radar-innovation-timeline · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: SECTORS,
    orient: "horizontal",
    left: "center",
    top: 68,
    itemWidth: 16,
    itemHeight: 16,
    itemGap: 26,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${p.data.name}<br/>${p.seriesName} · ${RINGS[Math.floor(p.data.value[0])]}`,
  },
  polar: { center: [CENTER_X, CENTER_Y], radius: [INNER_R, OUTER_R] },
  angleAxis: {
    type: "value",
    min: 0,
    max: 360,
    startAngle: 90,
    clockwise: true,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  radiusAxis: {
    type: "value",
    min: 0,
    max: RINGS.length,
    interval: 1,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  graphic: [...ringBands, ...dividers, ...sectorLabels, ...ringLabels],
  series,
});
