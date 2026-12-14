// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-25
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: the item label and one boolean membership column per circle
const ITEM = "Item";  // role: item
const CIRCLE_A = "Overhyped";  // role: circle_a
const CIRCLE_B = "Actually Useful";  // role: circle_b
const CIRCLE_C = "Secretly Loved";  // role: circle_c

// Data: one row per item, with its membership in each circle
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
// Geometry in CSS px of the 1200×1200 mount (2400×2400 PNG at dpr=2): three equal
// circles on an equilateral triangle, centred on the canvas
const R = 225;
const circles = [
  { name: CIRCLE_A, cx: 600, cy: 515, label: [600, 256], color: t.palette[0] },
  { name: CIRCLE_B, cx: 474, cy: 733, label: [330, 985], color: t.palette[1] },
  { name: CIRCLE_C, cx: 726, cy: 733, label: [870, 985], color: t.palette[2] },
];
const ITEM_FS = 14;
const ITEM_LS = 24;

// Label anchor of each zone, keyed by membership in circles A, B, C
const zoneCenter = {
  "100": [600, 398], "010": [370, 818], "001": [830, 818],
  "110": [500, 565], "101": [700, 565], "011": [600, 816],
  "111": [600, 658], "000": [600, 1100],
};

// Semi-transparent fill from a palette hex
const rgba = (hex, a) =>
  `rgba(${[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(",")},${a})`;

const chart = echarts.init(document.getElementById("container"));

const circleGraphics = circles.map((c) => ({
  type: "circle",
  shape: { cx: c.cx, cy: c.cy, r: R },
  style: { fill: rgba(c.color, 0.18), stroke: c.color, lineWidth: 2.5 },
  z: 5,
}));

// Category names outside each circle, serif for an editorial feel
const catLabelGraphics = circles.map((c) => ({
  type: "text",
  z: 20,
  style: {
    text: c.name,
    x: c.label[0],
    y: c.label[1],
    textAlign: "center",
    textVerticalAlign: "middle",
    fill: c.color,
    fontSize: 17,
    fontWeight: "bold",
    fontFamily: 'Georgia, "Times New Roman", serif',
  },
}));

// Item labels stacked vertically around their zone anchor
const zones = {};
data.forEach((d) => {
  const key = circles.map((c) => (d[c.name] ? "1" : "0")).join("");
  (zones[key] = zones[key] || []).push(d[ITEM]);
});
const itemGraphics = Object.entries(zones).flatMap(([key, items]) =>
  items.map((item, i) => ({
    type: "text",
    z: 20,
    style: {
      text: "· " + item,
      x: zoneCenter[key][0],
      y: zoneCenter[key][1] + (i - (items.length - 1) / 2) * ITEM_LS,
      textAlign: "center",
      textVerticalAlign: "middle",
      fill: t.inkSoft,
      fontSize: ITEM_FS,
      fontFamily: '"Helvetica Neue", Arial, sans-serif',
      fontWeight: "normal",
    },
  })),
);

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
  graphic: [...circleGraphics, ...catLabelGraphics, ...itemGraphics],
});
