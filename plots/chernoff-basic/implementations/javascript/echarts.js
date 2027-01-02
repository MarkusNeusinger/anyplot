// anyplot.ai
// chernoff-basic: Chernoff Faces for Multivariate Data
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COMPANY = "Company"; // role: observation_id
const SECTOR = "Sector"; // role: extra
const METRICS = [
  "Revenue growth",
  "Profit margin",
  "Liquidity ratio",
  "Debt-to-equity",
  "Market share",
  "R&D investment",
  "Customer satisfaction",
  "Employee retention",
]; // role: variable_

// Data: replace this block with your own records, one object per row
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const names = {
  Tech: ["Quenlo Systems", "Vertex Cloud", "Pulsewave Robotics", "Arclight AI"],
  Retail: ["Meridian Mart", "Cascade Outfitters", "Harborline Goods", "Willow & Oak"],
  Finance: ["Ombrel Capital", "Tallowick Trust", "Silverline Bank", "Compass Holdings"],
};
const ranges = [
  [-5, 25],
  [-10, 30],
  [0.5, 3.0],
  [0.2, 2.5],
  [1, 35],
  [1, 15],
  [40, 95],
  [60, 98],
];
const data = Object.entries(names).flatMap(([sector, companies]) =>
  companies.map((company) => ({
    [COMPANY]: company,
    [SECTOR]: sector,
    ...Object.fromEntries(METRICS.map((m, i) => [m, ranges[i][0] + rand() * (ranges[i][1] - ranges[i][0])])),
  })),
);

// Plot: reads only data and the constants above
// Each metric, by its position in METRICS, drives one facial feature
const metrics = METRICS;
const [REVENUE_GROWTH, PROFIT_MARGIN, LIQUIDITY, DEBT_EQUITY, MARKET_SHARE, RD_INVESTMENT, SATISFACTION, RETENTION] = METRICS;
const sectors = [...new Set(data.map((d) => d[SECTOR]))];
const sectorColors = sectors.map((_, i) => t.palette[i % t.palette.length]);

// Normalize each metric to 0-1 across companies (common scale before mapping)
const lows = {};
const highs = {};
metrics.forEach((m) => {
  const vals = data.map((d) => d[m]).filter((v) => v != null);
  lows[m] = Math.min(...vals);
  highs[m] = Math.max(...vals);
});
const norm = (d, m) => (highs[m] > lows[m] && d[m] != null ? (d[m] - lows[m]) / (highs[m] - lows[m]) : 0.5);

// Grid layout
const cols = 4;
const gridRows = Math.ceil(data.length / cols);
const marginTop = size.height * 0.15;
const marginBottom = size.height * 0.14;
const marginLeft = size.width * 0.05;
const marginRight = size.width * 0.05;
const cellW = (size.width - marginLeft - marginRight) / cols;
const cellH = (size.height - marginTop - marginBottom) / gridRows;
const baseR = Math.min(cellW, cellH) * 0.33;

// One face per row: grid position + feature fractions (normalized metric -> shape fraction)
const faces = data.map((d, i) => ({
  name: d[COMPANY],
  color: sectorColors[sectors.indexOf(d[SECTOR])],
  cx: marginLeft + cellW * ((i % cols) + 0.5),
  cy: marginTop + cellH * (Math.floor(i / cols) + 0.5) - cellH * 0.08,
  widthScale: 0.8 + 0.35 * norm(d, REVENUE_GROWTH),
  heightScale: 0.8 + 0.35 * norm(d, PROFIT_MARGIN),
  eyeSizeFrac: 0.09 + 0.11 * norm(d, MARKET_SHARE),
  eyeSpacingFrac: 0.28 + 0.22 * norm(d, SATISFACTION),
  browSlantFrac: 2 * norm(d, DEBT_EQUITY) - 1,
  noseLengthFrac: 0.15 + 0.28 * norm(d, RD_INVESTMENT),
  mouthWidthFrac: 0.35 + 0.35 * norm(d, LIQUIDITY),
  curvatureFrac: norm(d, RETENTION) - 0.5,
}));

const renderItem = (params, api) => {
  const c = faces[params.dataIndex];
  const [px, py] = api.coord([api.value(0), api.value(1)]);
  const faceRx = baseR * c.widthScale;
  const faceRy = baseR * c.heightScale;
  const eyeSize = faceRx * c.eyeSizeFrac;
  const eyeSpacingHalf = faceRx * c.eyeSpacingFrac;
  const eyeY = -faceRy * 0.15;
  // slant runs from -1 (inner ends raised) over 0 (level) to +1 (inner ends lowered);
  // the lowest brow point stays a visible gap above the eye at any slant
  const browAmp = faceRy * 0.09;
  const browSlant = browAmp * c.browSlantFrac;
  const browY = eyeY - eyeSize - faceRy * 0.05 - browAmp;
  const browHalfLen = faceRx * 0.2;
  const noseTopY = eyeY + eyeSize * 0.5;
  const noseBottomY = noseTopY + faceRy * c.noseLengthFrac;
  const noseHalfWidth = faceRx * 0.07;
  const mouthY = faceRy * 0.48;
  const mouthHalfWidth = faceRx * c.mouthWidthFrac;
  const curvature = c.curvatureFrac * faceRy * 0.5;

  return {
    type: "group",
    x: px,
    y: py,
    children: [
      // face outline (a true ellipse, so the stroke has the same thickness everywhere)
      {
        type: "ellipse",
        shape: { cx: 0, cy: 0, rx: faceRx, ry: faceRy },
        style: { fill: t.elevatedBg, stroke: c.color, lineWidth: 3 },
      },
      // eyes
      { type: "circle", shape: { cx: -eyeSpacingHalf, cy: eyeY, r: eyeSize }, style: { fill: t.ink } },
      { type: "circle", shape: { cx: eyeSpacingHalf, cy: eyeY, r: eyeSize }, style: { fill: t.ink } },
      // eyebrows (inner end raised at low debt-to-equity, lowered at high)
      {
        type: "line",
        shape: {
          x1: -eyeSpacingHalf - browHalfLen, y1: browY - browSlant,
          x2: -eyeSpacingHalf + browHalfLen, y2: browY + browSlant,
        },
        style: { stroke: t.ink, lineWidth: 3 },
      },
      {
        type: "line",
        shape: {
          x1: eyeSpacingHalf + browHalfLen, y1: browY - browSlant,
          x2: eyeSpacingHalf - browHalfLen, y2: browY + browSlant,
        },
        style: { stroke: t.ink, lineWidth: 3 },
      },
      // nose: an open triangle, wider at the base
      {
        type: "polyline",
        shape: { points: [[-noseHalfWidth, noseBottomY], [0, noseTopY], [noseHalfWidth, noseBottomY]] },
        style: { stroke: t.ink, lineWidth: 2.5, fill: "none", lineJoin: "round" },
      },
      // mouth (positive curvature = corners pulled up = smile)
      {
        type: "bezierCurve",
        shape: {
          x1: -mouthHalfWidth, y1: mouthY, x2: mouthHalfWidth, y2: mouthY,
          cpx1: -mouthHalfWidth * 0.5, cpy1: mouthY + curvature,
          cpx2: mouthHalfWidth * 0.5, cpy2: mouthY + curvature,
        },
        style: { stroke: t.ink, lineWidth: 3, fill: "none" },
      },
      // label
      {
        type: "text",
        style: {
          text: c.name, x: 0, y: faceRy + 14,
          fill: t.ink, fontSize: 16, fontWeight: 500,
          align: "center", verticalAlign: "top",
        },
      },
    ],
  };
};

// Sector legend (static color key, top-right)
const legend = sectors.map((name, i) => ({
  type: "group",
  x: size.width - marginRight - 160,
  y: 24 + i * 26,
  children: [
    { type: "circle", shape: { cx: 0, cy: 0, r: 8 }, style: { fill: sectorColors[i] } },
    {
      type: "text",
      style: { text: `${name} sector`, x: 16, y: 0, fill: t.ink, fontSize: 16, align: "left", verticalAlign: "middle" },
    },
  ],
}));

// Feature key: which metric drives which facial feature
const featureKey = [
  ["Face width", REVENUE_GROWTH], ["Face height", PROFIT_MARGIN],
  ["Eye size", MARKET_SHARE], ["Eye spacing", SATISFACTION],
  ["Eyebrow slant", DEBT_EQUITY], ["Nose length", RD_INVESTMENT],
  ["Mouth width", LIQUIDITY], ["Mouth curve (smile)", RETENTION],
];
const keyTop = size.height - marginBottom + 22;
const key = [
  {
    type: "text",
    x: marginLeft, y: keyTop - 6,
    style: { text: "Key: facial feature ← metric (each normalized to 0–1)", fill: t.ink, fontSize: 16, fontWeight: "bold", verticalAlign: "middle" },
  },
  ...featureKey.map(([feature, metric], i) => ({
    type: "text",
    x: marginLeft + cellW * (i % cols),
    y: keyTop + 28 + Math.floor(i / cols) * 28,
    style: { text: `${feature} ← ${metric}`, fill: t.inkSoft, fontSize: 16, verticalAlign: "middle" },
  })),
];

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "chernoff-basic · javascript · echarts · anyplot.ai",
    subtext: `Each face encodes ${metrics.length} normalized financial-health metrics via facial features, grouped by sector`,
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: 24, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink, fontSize: 16 },
    formatter: (p) => {
      const row = data[p.dataIndex];
      const lines = METRICS.map((m) => `${m}: ${row[m].toFixed(1)}`);
      return `<b>${row[COMPANY]}</b> (${row[SECTOR]} sector)<br/>${lines.join("<br/>")}`;
    },
  },
  graphic: [...legend, ...key],
  grid: { left: 0, right: 0, top: 0, bottom: 0 },
  xAxis: { type: "value", show: false, min: 0, max: size.width },
  yAxis: { type: "value", show: false, min: 0, max: size.height, inverse: true },
  series: [{ type: "custom", renderItem, data: faces.map((f) => ({ name: f.name, value: [f.cx, f.cy] })) }],
});
