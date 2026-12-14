// anyplot.ai
// ternary-basic: Basic Ternary Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: square

// ECharts has no built-in ternary coordinate system, so the triangle, grid
// lines, and tick/vertex labels are laid out here as plain pixel geometry
// (barycentric -> Cartesian) and drawn with the `graphic` component. Data
// points still go through a real (coordinate-less) `custom` series so
// tooltip/hover stay genuinely interactive in the emitted HTML.

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COPPER = "Copper (wt %)"; // role: component_a
const ZINC = "Zinc (wt %)"; // role: component_b
const TIN = "Tin (wt %)"; // role: component_c

// Data: bronze alloy samples, replace this block with your own records
function makeRng(seed) {
  let s = seed >>> 0;
  return function () {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}
const rng = makeRng(42);
function gaussian() {
  const u1 = Math.max(rng(), 1e-6);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const data = Array.from({ length: 70 }, () => {
  const copper = Math.max(88 + gaussian() * 3, 70);
  const zinc = Math.max(2 + gaussian() * 1, 0.2);
  const tin = Math.max(10 + gaussian() * 2.5, 0.5);
  const total = copper + zinc + tin;
  return { [COPPER]: (copper / total) * 100, [ZINC]: (zinc / total) * 100, [TIN]: (tin / total) * 100 };
});

// Plot: shares re-normalised to 100 so any table of three components works
const samples = data
  .filter((d) => [COPPER, ZINC, TIN].every((k) => Number.isFinite(d[k])))
  .map((d) => {
    const total = d[COPPER] + d[ZINC] + d[TIN] || 1;
    return [(d[COPPER] / total) * 100, (d[ZINC] / total) * 100, (d[TIN] / total) * 100];
  });

// --- Triangle geometry (pixel space, apex-up) -------------------------------
const marginTop = 170;
const marginBottom = 110;
const marginSide = 130;
const availW = size.width - 2 * marginSide;
const availH = size.height - marginTop - marginBottom;
const sideLen = Math.min(availW, availH / (Math.sqrt(3) / 2));
const triHeight = sideLen * (Math.sqrt(3) / 2);
const top = marginTop + (availH - triHeight) / 2;
const bottom = top + triHeight;
const cx = size.width / 2;
const left = cx - sideLen / 2;
const right = cx + sideLen / 2;

const APEX = { x: cx, y: top }; // component_c = 100
const BL = { x: left, y: bottom }; // component_a = 100
const BR = { x: right, y: bottom }; // component_b = 100
const centroid = { x: (APEX.x + BL.x + BR.x) / 3, y: (APEX.y + BL.y + BR.y) / 3 };

function ternaryToPixel(a, b, c) {
  return {
    x: (a * BL.x + b * BR.x + c * APEX.x) / 100,
    y: (a * BL.y + b * BR.y + c * APEX.y) / 100,
  };
}

// Point `dist` px beyond `to`, continuing the line that runs from `from` to `to`
function extend(from, to, dist) {
  const len = Math.hypot(to.x - from.x, to.y - from.y) || 1;
  return { x: to.x + ((to.x - from.x) / len) * dist, y: to.y + ((to.y - from.y) / len) * dist };
}

// --- Grid lines at 20% intervals + edge ticks continuing each grid line -----
// Each tick is the outward continuation of the grid line of the component it
// measures, so its label reads against that component only.
const levels = [20, 40, 60, 80];
const gridLineShapes = [];
const tickElements = [];

function addTick(from, to, align, verticalAlign, text) {
  const tickEnd = extend(from, to, 12);
  const labelPos = extend(from, to, 30);
  tickElements.push(
    { type: "line", shape: { x1: to.x, y1: to.y, x2: tickEnd.x, y2: tickEnd.y }, style: { stroke: t.inkSoft, lineWidth: 1.5 } },
    { type: "text", style: { text, x: labelPos.x, y: labelPos.y, fill: t.inkSoft, fontSize: 16, align, verticalAlign } },
  );
}

levels.forEach((L) => {
  const constA = [ternaryToPixel(L, 100 - L, 0), ternaryToPixel(L, 0, 100 - L)];
  const constB = [ternaryToPixel(100 - L, L, 0), ternaryToPixel(0, L, 100 - L)];
  const constC = [ternaryToPixel(100 - L, 0, L), ternaryToPixel(0, 100 - L, L)];
  gridLineShapes.push(constA, constB, constC);

  // Copper ticks on the left edge, Zinc on the bottom edge, Tin on the right edge
  addTick(constA[0], constA[1], "right", "middle", String(L));
  addTick(constB[1], constB[0], "center", "top", String(L));
  addTick(constC[0], constC[1], "left", "middle", String(L));
});

// --- Vertex labels ------------------------------------------------------
const vertexLabels = [
  { point: APEX, edgeA: BR, edgeB: BL, text: TIN },
  { point: BL, edgeA: APEX, edgeB: BR, text: COPPER },
  { point: BR, edgeA: BL, edgeB: APEX, text: ZINC },
].map(({ point, text }) => {
  const dir = { x: point.x - centroid.x, y: point.y - centroid.y };
  const len = Math.hypot(dir.x, dir.y) || 1;
  const pos = { x: point.x + (dir.x / len) * 50, y: point.y + (dir.y / len) * 50 };
  return {
    type: "text",
    style: { text, x: pos.x, y: pos.y, fill: t.ink, fontSize: 22, fontWeight: 600, align: "center", verticalAlign: "middle" },
  };
});

// --- Title (fontsize scales down for titles longer than the 67-char baseline)
const title = "Bronze Alloy Composition · ternary-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

// --- Chart -------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  tooltip: {
    formatter: (params) => {
      const [copper, zinc, tin] = params.data;
      return `${COPPER}: ${copper.toFixed(1)}<br/>${ZINC}: ${zinc.toFixed(1)}<br/>${TIN}: ${tin.toFixed(1)}`;
    },
  },
  graphic: {
    elements: [
      {
        type: "polyline",
        z: 1,
        shape: { points: [[APEX.x, APEX.y], [BL.x, BL.y], [BR.x, BR.y], [APEX.x, APEX.y]] },
        style: { stroke: t.inkSoft, lineWidth: 2.5, fill: "transparent" },
      },
      ...gridLineShapes.map(([p1, p2]) => ({
        type: "line",
        z: 1,
        shape: { x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y },
        style: { stroke: t.grid, lineWidth: 1 },
      })),
      ...tickElements.map((el) => ({ ...el, z: 1 })),
      ...vertexLabels.map((el) => ({ ...el, z: 1 })),
    ],
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "none",
      z: 2,
      data: samples,
      renderItem: (params, api) => {
        const p = ternaryToPixel(api.value(0), api.value(1), api.value(2));
        return {
          type: "circle",
          shape: { cx: p.x, cy: p.y, r: 5.5 },
          style: { fill: t.palette[0], stroke: t.pageBg, lineWidth: 1, opacity: 0.8 },
        };
      },
    },
  ],
});
