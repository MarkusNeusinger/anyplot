// anyplot.ai
// bar-3d-categorical: 3D Bar Chart for Categorical Comparison
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const REGION = "Region";  // role: x_category
const PRODUCT_LINE = "Product line";  // role: y_category
const SCORE = "Satisfaction score";  // role: value

// Data: replace this block with your own records, one object per row
// Customer satisfaction score (0-100) by product line and region.
const data = [
  { [REGION]: "North", [PRODUCT_LINE]: "Electronics", [SCORE]: 82 },
  { [REGION]: "South", [PRODUCT_LINE]: "Electronics", [SCORE]: 76 },
  { [REGION]: "East", [PRODUCT_LINE]: "Electronics", [SCORE]: 88 },
  { [REGION]: "West", [PRODUCT_LINE]: "Electronics", [SCORE]: 91 },
  { [REGION]: "North", [PRODUCT_LINE]: "Apparel", [SCORE]: 74 },
  { [REGION]: "South", [PRODUCT_LINE]: "Apparel", [SCORE]: 69 },
  { [REGION]: "East", [PRODUCT_LINE]: "Apparel", [SCORE]: 81 },
  { [REGION]: "West", [PRODUCT_LINE]: "Apparel", [SCORE]: 77 },
  { [REGION]: "North", [PRODUCT_LINE]: "Home Goods", [SCORE]: 90 },
  { [REGION]: "South", [PRODUCT_LINE]: "Home Goods", [SCORE]: 85 },
  { [REGION]: "East", [PRODUCT_LINE]: "Home Goods", [SCORE]: 93 },
  { [REGION]: "West", [PRODUCT_LINE]: "Home Goods", [SCORE]: 88 },
  { [REGION]: "North", [PRODUCT_LINE]: "Grocery", [SCORE]: 95 },
  { [REGION]: "South", [PRODUCT_LINE]: "Grocery", [SCORE]: 91 },
  { [REGION]: "East", [PRODUCT_LINE]: "Grocery", [SCORE]: 89 },
  { [REGION]: "West", [PRODUCT_LINE]: "Grocery", [SCORE]: 97 },
];

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const productLines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const cells = data.filter((d) => d[SCORE] != null).map((d) => ({
  col: regions.indexOf(d[REGION]),
  row: productLines.indexOf(d[PRODUCT_LINE]),
  xLabel: d[REGION],
  yLabel: d[PRODUCT_LINE],
  value: d[SCORE],
}));
const values = data.map((d) => d[SCORE]).filter((v) => v != null);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const AXIS_STEP = 20;
const axisMax = Math.ceil(maxValue / AXIS_STEP) * AXIS_STEP; // value axis starts at zero

// Imprint sequential ramp (marks stops) sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const seqColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Isometric projection (elevation ~30deg, azimuth ~45deg) ---------------
// The depth factor is pushed slightly beyond a literal sin(30deg) so that
// consecutive rows/columns stay clear of each other even at max bar height —
// a purely 30deg depth step would let a tall back bar visually collide with
// a short bar one row closer (their screen-space heights overlap).
const ISO_ANGLE = (30 * Math.PI) / 180;
const COS_A = Math.cos(ISO_ANGLE);
const DEPTH_A = 0.574; // ~elevation 35deg equivalent, for readable depth spacing
const CELL = 140; // grid spacing along each categorical axis
const PAD = 0.32; // half bar footprint (cell units) — leaves a visible gap
const MAX_BAR_H = 140; // px for the tallest bar
const LABEL_MARGIN = 40; // px beyond the grid's silhouette for axis labels

function projectRaw(col, row, z) {
  const x = (col - row) * COS_A * CELL;
  const y = (col + row) * DEPTH_A * CELL - z;
  return [x, y];
}

function barHeight(value) {
  return (value / axisMax) * MAX_BAR_H;
}

// --- Center the isometric grid inside the mount -----------------------------
const TOP_MARGIN = 110;
const BOTTOM_MARGIN = 70;
const LEFT_MARGIN = 210;
const RIGHT_MARGIN = 190;
const midRow = (productLines.length - 1) / 2;
const midCol = (regions.length - 1) / 2;

const rawPoints = [];
for (const rowEdge of [-PAD, productLines.length - 1 + PAD]) {
  for (const colEdge of [-PAD, regions.length - 1 + PAD]) {
    rawPoints.push(projectRaw(colEdge, rowEdge, 0));
  }
}
cells.forEach(({ col, row, value }) => {
  rawPoints.push(projectRaw(col - PAD, row - PAD, barHeight(value)));
});
// Axis labels sit beside their own row or column: regions along the
// front-left edge of the floor, product lines along its front-right edge.
const EDGE = 0.5; // floor edge, half a cell beyond the outermost bar centre
const REGION_LABEL_ROW = productLines.length - 1 + EDGE + 0.5;
const REGION_TITLE_ROW = productLines.length - 1 + EDGE + 1.2;
const PRODUCT_LABEL_COL = regions.length - 1 + EDGE + 0.5;
const PRODUCT_TITLE_COL = regions.length - 1 + EDGE + 1.7;
const EDGE_ANGLE = Math.atan2(DEPTH_A, COS_A); // slope of a floor edge on screen
// Value axis stands beside the right corner of the grid, clear of every bar
const AXIS_COL = regions.length + 2.2;
const AXIS_ROW = -PAD;
const axisBaseRaw = projectRaw(AXIS_COL, AXIS_ROW, 0);
rawPoints.push([axisBaseRaw[0] + 60, axisBaseRaw[1]]);
rawPoints.push([axisBaseRaw[0], axisBaseRaw[1] - MAX_BAR_H - 40]);
regions.forEach((_, col) => rawPoints.push(projectRaw(col, REGION_LABEL_ROW, 0)));
productLines.forEach((_, row) => rawPoints.push(projectRaw(PRODUCT_LABEL_COL, row, 0)));
rawPoints.push(projectRaw(PRODUCT_LABEL_COL, midRow, 0).map((v, k) => (k === 0 ? v + 110 : v)));
rawPoints.push(projectRaw(midCol, REGION_TITLE_ROW, 0).map((v, k) => (k === 0 ? v - 60 : v + 20)));
rawPoints.push(projectRaw(PRODUCT_TITLE_COL, midRow, 0));

const rawXs = rawPoints.map((p) => p[0]);
const rawYs = rawPoints.map((p) => p[1]);
const rawMinX = Math.min(...rawXs);
const rawMaxX = Math.max(...rawXs);
const rawMinY = Math.min(...rawYs);
const rawMaxY = Math.max(...rawYs);

const drawWidth = size.width - LEFT_MARGIN - RIGHT_MARGIN;
const drawHeight = size.height - TOP_MARGIN - BOTTOM_MARGIN;
const originX = LEFT_MARGIN + (drawWidth - (rawMaxX - rawMinX)) / 2 - rawMinX;
const originY = TOP_MARGIN + (drawHeight - (rawMaxY - rawMinY)) / 2 - rawMinY;

// Side-face shade: scale the top color's RGB towards black
function shade(color, k) {
  const [r, g, b] = echarts.color.parse(color);
  return `rgb(${Math.round(r * k)},${Math.round(g * k)},${Math.round(b * k)})`;
}

function project(col, row, z) {
  const [x, y] = projectRaw(col, row, z);
  return [x + originX, y + originY];
}

// --- Floor grid — relates bars to their categorical position ---------------
function gridLine(p1, p2) {
  return {
    type: "line",
    shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
    style: { stroke: t.grid, lineWidth: 1.5 },
    silent: true,
  };
}

const chromeElements = [];
for (let row = 0; row <= productLines.length; row++) {
  chromeElements.push(gridLine(project(-EDGE, row - EDGE, 0), project(regions.length - EDGE, row - EDGE, 0)));
}
for (let col = 0; col <= regions.length; col++) {
  chromeElements.push(gridLine(project(col - EDGE, -EDGE, 0), project(col - EDGE, productLines.length - EDGE, 0)));
}

// Axis category labels, each at the outer end of its own column or row
regions.forEach((label, col) => {
  const [x, y] = project(col, REGION_LABEL_ROW, 0);
  chromeElements.push({
    type: "text",
    style: { text: label, x, y, fill: t.inkSoft, fontSize: 15, align: "center", verticalAlign: "middle" },
    silent: true,
  });
});
productLines.forEach((label, row) => {
  const [x, y] = project(PRODUCT_LABEL_COL, row, 0);
  chromeElements.push({
    type: "text",
    style: { text: label, x, y, fill: t.inkSoft, fontSize: 15, align: "left", verticalAlign: "middle" },
    silent: true,
  });
});

// Axis titles
const axisBase = project(AXIS_COL, AXIS_ROW, 0);
const regionTitle = project(midCol, REGION_TITLE_ROW, 0);
chromeElements.push({
  type: "text",
  x: regionTitle[0],
  y: regionTitle[1],
  rotation: -EDGE_ANGLE,
  style: { text: REGION, x: 0, y: 0, fill: t.ink, fontSize: 18, align: "center", verticalAlign: "middle" },
  silent: true,
});
const productTitle = project(PRODUCT_TITLE_COL, midRow, 0);
chromeElements.push({
  type: "text",
  x: productTitle[0],
  y: productTitle[1],
  rotation: EDGE_ANGLE,
  style: { text: PRODUCT_LINE, x: 0, y: 0, fill: t.ink, fontSize: 18, align: "center", verticalAlign: "middle" },
  silent: true,
});

// Value axis: vertical line from zero with ticks and labels
chromeElements.push({
  type: "line",
  shape: { x1: axisBase[0], y1: axisBase[1], x2: axisBase[0], y2: axisBase[1] - barHeight(axisMax) },
  style: { stroke: t.inkSoft, lineWidth: 2 },
  silent: true,
});
for (let v = 0; v <= axisMax; v += AXIS_STEP) {
  const y = axisBase[1] - barHeight(v);
  chromeElements.push({
    type: "line",
    shape: { x1: axisBase[0], y1: y, x2: axisBase[0] + 10, y2: y },
    style: { stroke: t.inkSoft, lineWidth: 2 },
    silent: true,
  });
  chromeElements.push({
    type: "text",
    style: { text: String(v), x: axisBase[0] + 16, y, fill: t.inkSoft, fontSize: 14, align: "left", verticalAlign: "middle" },
    silent: true,
  });
}
chromeElements.push({
  type: "text",
  style: { text: SCORE, x: axisBase[0], y: axisBase[1] - barHeight(axisMax) - 22, fill: t.ink, fontSize: 18, align: "center", verticalAlign: "bottom" },
  silent: true,
});

// Legend title above the visualMap color bar (visualMap draws the gradient + min/max itself)
const legendWidth = 26;
const legendTop = TOP_MARGIN + 40;
const legendHeight = 340;
const legendRight = 84; // = 110 - legendWidth, mirrors the grid's RIGHT_MARGIN framing
chromeElements.push({
  type: "text",
  style: {
    text: SCORE.replace(" ", "\n"),
    x: size.width - legendRight - legendWidth / 2,
    y: legendTop - 20,
    fill: t.inkSoft,
    fontSize: 14,
    align: "center",
    verticalAlign: "bottom",
  },
  silent: true,
});

// --- Custom series: each data item renders one isometric 3D bar ------------
// Bound to the real dataset (value, col, row) so ECharts drives color via
// visualMap and keeps tooltip/hover interactivity, instead of static shapes.
function renderItem(params, api) {
  const value = api.value(0);
  const col = api.value(1);
  const row = api.value(2);
  const h = barHeight(value);
  const topColor = api.visual("color");
  const rightColor = shade(topColor, 0.82);
  const leftColor = shade(topColor, 0.64);

  const baseFront = project(col + PAD, row + PAD, 0);
  const baseLeft = project(col - PAD, row + PAD, 0);
  const baseRight = project(col + PAD, row - PAD, 0);
  const topFront = project(col + PAD, row + PAD, h);
  const topLeft = project(col - PAD, row + PAD, h);
  const topRight = project(col + PAD, row - PAD, h);
  const topBack = project(col - PAD, row - PAD, h);
  const topCenter = project(col, row, h);

  const face = (points, fill) => ({
    type: "polygon",
    shape: { points },
    style: { fill, stroke: t.pageBg, lineWidth: 1.5 },
  });

  return {
    type: "group",
    z2: col + row,
    children: [
      face([baseLeft, baseFront, topFront, topLeft], leftColor),
      face([baseFront, baseRight, topRight, topFront], rightColor),
      face([topBack, topLeft, topFront, topRight], topColor),
      {
        // Anchored at the top face's own centroid (not its back edge) so the
        // label always sits within its own bar's footprint, never drifting
        // over a taller neighbor drawn at a different depth.
        type: "text",
        style: {
          text: String(value),
          x: topCenter[0],
          y: topCenter[1],
          fill: t.ink,
          fontSize: 14,
          fontWeight: 600,
          align: "center",
          verticalAlign: "middle",
          backgroundColor: t.elevatedBg,
          borderColor: t.grid,
          borderWidth: 1,
          borderRadius: 4,
          padding: [2, 5],
        },
      },
    ],
  };
}

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bar-3d-categorical · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: { trigger: "item" },
  visualMap: {
    dimension: 0,
    min: minValue,
    max: maxValue,
    inRange: { color: seqColors },
    orient: "vertical",
    right: legendRight,
    top: legendTop,
    itemWidth: legendWidth,
    itemHeight: legendHeight,
    text: [String(maxValue), String(minValue)],
    textGap: 10,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  graphic: chromeElements,
  series: [
    {
      type: "custom",
      // No axis-based coordinate system backs this chart (the isometric
      // projection is computed manually in renderItem); without this,
      // ECharts' custom series defaults to cartesian2d and throws for
      // missing xAxis/yAxis components.
      coordinateSystem: null,
      renderItem,
      data: cells.map((c) => ({
        name: `${c.xLabel} · ${c.yLabel}`,
        value: [c.value, c.col, c.row],
      })),
      tooltip: {
        formatter: (params) => `${params.name}<br/><b>${params.value[0]}</b> ${SCORE.toLowerCase()}`,
      },
    },
  ],
});
