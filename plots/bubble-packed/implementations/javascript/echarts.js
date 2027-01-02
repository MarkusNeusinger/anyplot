// anyplot.ai
// bubble-packed: Basic Packed Bubble Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width: W, height: H } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const CATEGORY = "App category";  // role: label
const REVENUE = "Revenue ($B per year)";  // role: value

// Data: replace this block with your own records, one object per row
// Global app-store revenue by category
const data = [
  { [CATEGORY]: "Games", [REVENUE]: 80 },
  { [CATEGORY]: "Social Networking", [REVENUE]: 18 },
  { [CATEGORY]: "Entertainment", [REVENUE]: 14 },
  { [CATEGORY]: "Photo & Video", [REVENUE]: 9 },
  { [CATEGORY]: "Health & Fitness", [REVENUE]: 7.5 },
  { [CATEGORY]: "Music", [REVENUE]: 6.5 },
  { [CATEGORY]: "Productivity", [REVENUE]: 6 },
  { [CATEGORY]: "Education", [REVENUE]: 5.5 },
  { [CATEGORY]: "Finance", [REVENUE]: 4.5 },
  { [CATEGORY]: "Shopping", [REVENUE]: 4 },
  { [CATEGORY]: "Business", [REVENUE]: 3.5 },
  { [CATEGORY]: "Lifestyle", [REVENUE]: 3 },
  { [CATEGORY]: "Utilities", [REVENUE]: 2.2 },
  { [CATEGORY]: "Travel", [REVENUE]: 1.6 },
  { [CATEGORY]: "Food & Drink", [REVENUE]: 1.3 },
  { [CATEGORY]: "Weather", [REVENUE]: 0.9 },
];

// Plot: reads only data and the constants above

// --- Layout geometry (square working area for a distortion-free pack) -------
const titleZone = Math.round(H * 0.105);
const sideMargin = Math.round(W * 0.05);
const bottomMargin = Math.round(H * 0.05);
const boxSize = Math.min(W - sideMargin * 2, H - titleZone - bottomMargin);
const gridLeft = Math.round((W - boxSize) / 2);
const gridTop = H - bottomMargin - boxSize;

// --- Circle packing (deterministic centering + collision simulation) -------
// No native packing series in ECharts — circles are laid out here in pixel
// units that match the square grid 1:1, then drawn with a plain scatter
// series (symbolSize = 2 * radius, position = simulated (x, y)).
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

const maxValue = Math.max(...data.map((d) => d[REVENUE]).filter((v) => v != null));
const radiusScale = boxSize * 0.15 / Math.sqrt(maxValue);
const radii = data.map((d) => radiusScale * Math.sqrt(d[REVENUE] ?? 0));

const n = data.length;
const cx = boxSize / 2;
const cy = boxSize / 2;
const positions = data.map((_, i) => {
  const angle = (i / n) * Math.PI * 2;
  const dist = boxSize * 0.28 * (0.6 + rand() * 0.4);
  return { x: cx + Math.cos(angle) * dist, y: cy + Math.sin(angle) * dist };
});

const PADDING = 6;
const ITERATIONS = 500;
const SETTLE = 300; // final collision-only passes so no pair is left overlapping
for (let iter = 0; iter < ITERATIONS + SETTLE; iter++) {
  const settling = iter >= ITERATIONS;
  for (let i = 0; i < n && !settling; i++) {
    positions[i].x += (cx - positions[i].x) * 0.02;
    positions[i].y += (cy - positions[i].y) * 0.02;
  }
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const dx = positions[j].x - positions[i].x;
      const dy = positions[j].y - positions[i].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 0.001;
      const minDist = radii[i] + radii[j] + PADDING;
      if (dist < minDist) {
        const overlap = (minDist - dist) / 2;
        const nx = dx / dist;
        const ny = dy / dist;
        positions[i].x -= nx * overlap;
        positions[i].y -= ny * overlap;
        positions[j].x += nx * overlap;
        positions[j].y += ny * overlap;
      }
    }
  }
  for (let i = 0; i < n && !settling; i++) {
    const r = radii[i];
    positions[i].x = Math.min(boxSize - r, Math.max(r, positions[i].x));
    positions[i].y = Math.min(boxSize - r, Math.max(r, positions[i].y));
  }
}

// The weak centering force leaves a residual drift after finite iterations —
// re-center the whole blob's bounding box onto the box center so it doesn't
// settle off-axis and waste canvas on one side.
function boundingBox() {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (let i = 0; i < n; i++) {
    minX = Math.min(minX, positions[i].x - radii[i]);
    maxX = Math.max(maxX, positions[i].x + radii[i]);
    minY = Math.min(minY, positions[i].y - radii[i]);
    maxY = Math.max(maxY, positions[i].y + radii[i]);
  }
  return { minX, maxX, minY, maxY };
}

let bbox = boundingBox();
const offsetX = cx - (bbox.minX + bbox.maxX) / 2;
const offsetY = cy - (bbox.minY + bbox.maxY) / 2;
for (let i = 0; i < n; i++) {
  positions[i].x += offsetX;
  positions[i].y += offsetY;
}

// Centering alone leaves a loosely-packed cluster far smaller than the box
// (collision padding + a weak central pull don't compact it fully) — scale
// the whole blob up around its own center so it fills most of the working
// square instead of leaving a wide, evenly-distributed margin on every side.
bbox = boundingBox();
const FILL_RATIO = 0.92;
const fillScale = (boxSize * FILL_RATIO) / Math.max(bbox.maxX - bbox.minX, bbox.maxY - bbox.minY);
for (let i = 0; i < n; i++) {
  positions[i].x = cx + (positions[i].x - cx) * fillScale;
  positions[i].y = cy + (positions[i].y - cy) * fillScale;
  radii[i] *= fillScale;
}

// One size for every name, taken from the "Lifestyle"-sized circle so the
// small circles' names read as large as the others'.
const LABEL_MIN_RADIUS = Math.max(...radii) * 0.115;
const labelRadius = radii[data.findIndex((d) => d[CATEGORY] === "Lifestyle")];
const LABEL_FONT = Math.max(14, Math.min(20, labelRadius * 0.18));

// Break a name onto two lines when one line would be wider than the circle.
function wrapName(rawName, r) {
  const name = String(rawName ?? "");
  const oneLineWidth = name.length * LABEL_FONT * 0.6;
  if (oneLineWidth <= r * 1.7 || !name.includes(" ")) return name;
  const words = name.split(" ");
  let best = name;
  let bestWidth = Infinity;
  for (let k = 1; k < words.length; k++) {
    const a = words.slice(0, k).join(" ");
    const b = words.slice(k).join(" ");
    const w = Math.max(a.length, b.length);
    if (w < bestWidth) { bestWidth = w; best = a + "\n" + b; }
  }
  return best;
}

const FILL = t.palette[0];
const bubbleData = data.map((d, i) => {
  const r = radii[i];
  return {
    name: d[CATEGORY],
    value: [positions[i].x, positions[i].y, d[REVENUE]],
    symbolSize: r * 2,
    itemStyle: {
      // Soft highlight (light source top-left) on the one shared fill.
      color: new echarts.graphic.RadialGradient(0.3, 0.3, 0.75, [
        { offset: 0, color: "#4DC4A2" },
        { offset: 1, color: FILL },
      ]),
      borderColor: t.pageBg,
      borderWidth: 1.5,
      borderType: "solid",
      opacity: 1,
    },
    label: {
      show: r > LABEL_MIN_RADIUS,
      position: "inside",
      formatter: wrapName(d[CATEGORY], r),
      color: "#1A1A17",
      fontSize: LABEL_FONT,
      fontWeight: 500,
      lineHeight: Math.round(LABEL_FONT * 1.15),
    },
    emphasis: { itemStyle: { opacity: 1 } },
  };
});

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bubble-packed · javascript · echarts · anyplot.ai",
    left: "center",
    top: Math.round(H * 0.045),
    subtext: `Circle area: ${REVENUE}`,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 18 },
  },
  tooltip: {
    formatter: (params) => `${params.name}<br/>${REVENUE}: ${params.value[2].toLocaleString()}`,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
  },
  grid: { left: gridLeft, top: gridTop, width: boxSize, height: boxSize },
  xAxis: { type: "value", min: 0, max: boxSize, show: false },
  yAxis: { type: "value", min: 0, max: boxSize, show: false },
  series: [
    {
      type: "scatter",
      symbol: "circle",
      data: bubbleData,
    },
  ],
});
