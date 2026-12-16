// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ITEM = "item"; // role: item
const CIRCLE_A = "Overhyped"; // role: circle_a
const CIRCLE_B = "Actually Useful"; // role: circle_b
const CIRCLE_C = "Secretly Loved"; // role: circle_c

// Data: replace this block with your own records, one object per row
const data = [
  { [ITEM]: "NFTs", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Metaverse", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Web3", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Google Maps", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Spreadsheets", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Git", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Wikipedia", [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "RSS Feeds", [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Notepad", [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "AI Assistants", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Cloud Storage", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Twitter / X", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Crypto Wallets", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Linux Terminal", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: true },
  { [ITEM]: "Plain Text", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: true },
  { [ITEM]: "Markdown", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: true },
];

// Plot: reads only data and the constants above
// Geometry in CSS px of the 1200x1200 mount; the value axes below use the same units
const R = 290; // circle radius
const D = 185; // distance of each circle centre from the diagram centroid
const CX = 600;
const CY = 690;
const ITEM_FS = 14;
const ITEM_LS = 24; // vertical line spacing of a zone's stack

const circleCols = [CIRCLE_A, CIRCLE_B, CIRCLE_C];
// Unit directions from the centroid: top, bottom-left, bottom-right
const dirs = [
  [0, -1],
  [-Math.sqrt(3) / 2, 0.5],
  [Math.sqrt(3) / 2, 0.5],
];
const circles = circleCols.map((name, k) => ({
  name,
  x: CX + dirs[k][0] * D,
  y: CY + dirs[k][1] * D,
  color: t.palette[k],
  dir: dirs[k],
}));

// Group the items by zone (membership pattern); the zone is the data, position is layout
const zones = new Map();
data.forEach((d) => {
  const members = circleCols.map((c, k) => (d[c] ? k : -1)).filter((k) => k >= 0);
  const key = members.join(",");
  if (!zones.has(key)) zones.set(key, { members, items: [] });
  zones.get(key).items.push(d[ITEM]);
});

// Anchor of a zone: pushed from the centroid toward its member circles
const zoneAnchor = (members) => {
  const n = members.length;
  if (n === 0) return [190, 250]; // outside the circles, in the surrounding whitespace
  if (n === circleCols.length) return [CX, CY];
  const sx = members.reduce((s, k) => s + dirs[k][0], 0);
  const sy = members.reduce((s, k) => s + dirs[k][1], 0);
  const len = Math.hypot(sx, sy);
  const reach = n === 1 ? D + 0.45 * R : 0.76 * R;
  return [CX + (sx / len) * reach, CY + (sy / len) * reach];
};

const itemPoints = [];
zones.forEach((zone) => {
  const [ax, ay] = zoneAnchor(zone.members);
  const n = zone.items.length;
  zone.items.forEach((name, i) => {
    itemPoints.push({ name: "· " + name, value: [ax, ay + (i - (n - 1) / 2) * ITEM_LS] });
  });
});

// Category names sit outside each circle, on its outer side
const namePoints = circles.map((c) => ({
  name: c.name,
  value: [c.x + c.dir[0] * (R + 24), c.y + c.dir[1] * (R + 24)],
  color: c.color,
  position: c.dir[0] < -0.3 ? "left" : c.dir[0] > 0.3 ? "right" : "top",
}));

const hiddenAxis = { type: "value", min: 0, max: 1200, show: false };
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: t.pageBg,
  title: {
    text: "venn-labeled-items · javascript · echarts · anyplot.ai",
    subtext: "Where hype, utility, and cult status overlap",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
    subtextStyle: {
      color: t.inkSoft,
      fontSize: 14,
      fontFamily: 'Georgia, "Times New Roman", serif',
      fontStyle: "italic",
    },
  },
  grid: { left: 0, right: 0, top: 0, bottom: 0 },
  xAxis: hiddenAxis,
  yAxis: { ...hiddenAxis, inverse: true },
  series: [
    {
      // Three equal circles with translucent fills and solid strokes
      type: "custom",
      silent: true,
      z: 1,
      data: circles.map((c) => [c.x, c.y, R, c.color]),
      renderItem: (params, api) => {
        const [px, py] = api.coord([api.value(0), api.value(1)]);
        const color = api.value(3);
        return {
          type: "circle",
          shape: { cx: px, cy: py, r: api.size([api.value(2), 0])[0] },
          style: { fill: echarts.color.modifyAlpha(color, 0.18), stroke: color, lineWidth: 2.5 },
        };
      },
    },
    {
      // Item labels, stacked inside their zone
      type: "scatter",
      silent: true,
      z: 3,
      symbolSize: 0,
      data: itemPoints,
      label: {
        show: true,
        position: "inside",
        formatter: "{b}",
        color: t.inkSoft,
        fontSize: ITEM_FS,
        fontFamily: '"Helvetica Neue", Arial, sans-serif',
      },
    },
    {
      // Category names outside the circles
      type: "scatter",
      silent: true,
      z: 3,
      symbolSize: 0,
      itemStyle: { opacity: 1 },
      data: namePoints.map((p) => ({
        name: p.name,
        value: p.value,
        label: { position: p.position, color: p.color, opacity: 1 },
      })),
      label: {
        show: true,
        formatter: "{b}",
        fontSize: 17,
        fontWeight: "bold",
        fontFamily: 'Georgia, "Times New Roman", serif',
      },
    },
  ],
});
