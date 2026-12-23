// anyplot.ai
// mindmap-basic: Mind Map with Colored Branches
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Node";  // role: node
const PARENT = "Parent";  // role: parent
const LABEL = "Label";  // role: label
const ORDER = "Sibling order";  // role: sibling_order

// Data: replace this block with your own records, one object per row
const data = [
  { [NODE]: "marathon", [PARENT]: null, [LABEL]: "Marathon training", [ORDER]: null },
  { [NODE]: "running", [PARENT]: "marathon", [LABEL]: "Running", [ORDER]: 1 },
  { [NODE]: "strength", [PARENT]: "marathon", [LABEL]: "Strength", [ORDER]: 2 },
  { [NODE]: "nutrition", [PARENT]: "marathon", [LABEL]: "Nutrition", [ORDER]: 3 },
  { [NODE]: "recovery", [PARENT]: "marathon", [LABEL]: "Recovery", [ORDER]: 4 },
  { [NODE]: "gear", [PARENT]: "marathon", [LABEL]: "Gear", [ORDER]: 5 },
  { [NODE]: "race_day", [PARENT]: "marathon", [LABEL]: "Race day", [ORDER]: 6 },
  { [NODE]: "long_runs", [PARENT]: "running", [LABEL]: "Long runs", [ORDER]: 2 },
  { [NODE]: "easy_runs", [PARENT]: "running", [LABEL]: "Easy runs", [ORDER]: 1 },
  { [NODE]: "intervals", [PARENT]: "running", [LABEL]: "Intervals", [ORDER]: 3 },
  { [NODE]: "fuel_practice", [PARENT]: "long_runs", [LABEL]: "Fuel practice", [ORDER]: 1 },
  { [NODE]: "negative_splits", [PARENT]: "long_runs", [LABEL]: "Negative splits", [ORDER]: 2 },
  { [NODE]: "repeats_400", [PARENT]: "intervals", [LABEL]: "400 m repeats", [ORDER]: 1 },
  { [NODE]: "tempo_runs", [PARENT]: "intervals", [LABEL]: "Tempo runs", [ORDER]: 2 },
  { [NODE]: "core_work", [PARENT]: "strength", [LABEL]: "Core work", [ORDER]: 1 },
  { [NODE]: "hill_sprints", [PARENT]: "strength", [LABEL]: "Hill sprints", [ORDER]: 2 },
  { [NODE]: "mobility", [PARENT]: "strength", [LABEL]: "Mobility drills", [ORDER]: 3 },
  { [NODE]: "carb_loading", [PARENT]: "nutrition", [LABEL]: "Carb loading", [ORDER]: 1 },
  { [NODE]: "hydration", [PARENT]: "nutrition", [LABEL]: "Hydration", [ORDER]: 2 },
  { [NODE]: "race_gels", [PARENT]: "nutrition", [LABEL]: "Gels on course", [ORDER]: 3 },
  { [NODE]: "electrolytes", [PARENT]: "hydration", [LABEL]: "Electrolytes", [ORDER]: 1 },
  { [NODE]: "sweat_test", [PARENT]: "hydration", [LABEL]: "Sweat test", [ORDER]: 2 },
  { [NODE]: "sleep", [PARENT]: "recovery", [LABEL]: "Sleep 8 h", [ORDER]: 1 },
  { [NODE]: "rest_days", [PARENT]: "recovery", [LABEL]: "Rest days", [ORDER]: 2 },
  { [NODE]: "foam_rolling", [PARENT]: "recovery", [LABEL]: "Foam rolling", [ORDER]: 3 },
  { [NODE]: "massage", [PARENT]: "recovery", [LABEL]: "Sports massage", [ORDER]: 4 },
  { [NODE]: "shoes", [PARENT]: "gear", [LABEL]: "Shoes", [ORDER]: 1 },
  { [NODE]: "gps_watch", [PARENT]: "gear", [LABEL]: "GPS watch", [ORDER]: 2 },
  { [NODE]: "race_kit", [PARENT]: "gear", [LABEL]: "Race kit", [ORDER]: 3 },
  { [NODE]: "rotate_pairs", [PARENT]: "shoes", [LABEL]: "Rotate two pairs", [ORDER]: 1 },
  { [NODE]: "replace_700", [PARENT]: "shoes", [LABEL]: "Replace at 700 km", [ORDER]: 2 },
  { [NODE]: "pacing", [PARENT]: "race_day", [LABEL]: "Pacing plan", [ORDER]: 1 },
  { [NODE]: "logistics", [PARENT]: "race_day", [LABEL]: "Logistics", [ORDER]: 2 },
  { [NODE]: "taper", [PARENT]: "race_day", [LABEL]: "Taper", [ORDER]: 3 },
  { [NODE]: "start_slow", [PARENT]: "pacing", [LABEL]: "Start slow", [ORDER]: 1 },
  { [NODE]: "target_pace", [PARENT]: "pacing", [LABEL]: "Target pace", [ORDER]: 2 },
  { [NODE]: "bib_pickup", [PARENT]: "logistics", [LABEL]: "Bib pickup", [ORDER]: 1 },
  { [NODE]: "travel", [PARENT]: "logistics", [LABEL]: "Travel to start", [ORDER]: 2 },
];

// Plot: reads only data and the constants above
const PAD = 24;  // chart padding in CSS px
const GAP_MAIN = 150;  // horizontal run of a main branch's curve, px
const GAP = 80;  // horizontal run of a deeper curve, px
const LABEL_PAD = 8;  // space between a label and the ends of its line, px
const BRANCH_GAP = 0.8;  // extra slots between neighbouring main branches

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
const measure = canvas.getContext("2d");
const family = Chart.defaults.font.family;

// Depth sets the size: lines get thinner and text smaller toward the outside
const lineWidth = (depth) => 12 * 0.55 ** (depth - 1);
const fontOf = (depth) => `${depth === 1 ? "bold " : ""}${Math.max(14, 28 - 4 * depth)}px ${family}`;
const textWidth = (text, font) => {
  measure.font = font;
  return measure.measureText(text).width;
};

// Tree from node and parent; children keep their sibling_order, then the data's order
const rows = data.filter((d) => d[NODE] != null);
const ids = new Set(rows.map((d) => String(d[NODE])));
const root = rows.find((d) => d[PARENT] == null) ?? rows[0];
const kids = new Map();
rows.forEach((d) => {
  if (d === root) return;
  const parent = d[PARENT] != null && ids.has(String(d[PARENT])) ? String(d[PARENT]) : String(root[NODE]);
  if (!kids.has(parent)) kids.set(parent, []);
  kids.get(parent).push(d);
});
kids.forEach((list) => list.sort((a, b) => (a[ORDER] ?? Infinity) - (b[ORDER] ?? Infinity)));

// Center topic: a large node in the neutral ink, its label on up to two lines
const rootLabel = String(root[LABEL] ?? root[NODE]);
const words = rootLabel.split(" ");
const rootLines = words.length > 1
  ? [words.slice(0, Math.ceil(words.length / 2)).join(" "), words.slice(Math.ceil(words.length / 2)).join(" ")]
  : [rootLabel];
const ROOT_FONT = `bold 26px ${family}`;
const rootRadius = Math.max(...rootLines.map((l) => textWidth(l, ROOT_FONT))) / 2 + 24;

// Layout: leaves take one slot each from the top, a parent sits midway between its first and last child
const nodes = [];
const visited = new Set([String(root[NODE])]);
let slot = 0;
const place = (row, depth, side, branch, xStart) => {
  visited.add(String(row[NODE]));
  const label = String(row[LABEL] ?? row[NODE]);
  const xEnd = xStart + side * (textWidth(label, fontOf(depth)) + 2 * LABEL_PAD);
  const node = { label, depth, side, branch, xStart, xEnd, y: 0, parent: null };
  nodes.push(node);
  const children = (kids.get(String(row[NODE])) ?? [])
    .filter((c) => !visited.has(String(c[NODE])))
    .map((c) => place(c, depth + 1, side, branch, xEnd + side * GAP));
  children.forEach((c) => (c.parent = node));
  node.y = children.length ? (children[0].y + children[children.length - 1].y) / 2 : -slot++;
  return node;
};

// Main branches split evenly: the first half on the right top to bottom, the rest on the left bottom to top
const mains = kids.get(String(root[NODE])) ?? [];
const split = Math.ceil(mains.length / 2);
[[mains.slice(0, split), 1], [mains.slice(split).reverse(), -1]].forEach(([branches, side]) => {
  slot = 0;
  const first = nodes.length;
  branches.forEach((row) => {
    place(row, 1, side, mains.indexOf(row), side * (rootRadius + GAP_MAIN));
    slot += BRANCH_GAP;
  });
  const sideNodes = nodes.slice(first);
  const middle = (Math.max(...sideNodes.map((n) => n.y)) + Math.min(...sideNodes.map((n) => n.y))) / 2;
  sideNodes.forEach((n) => (n.y -= middle));
});

// Each idea's line: a smooth S-curve from its parent's line end, then a straight run under its label
const curve = (x0, y0, x1, y1) =>
  Array.from({ length: 33 }, (_, k) => {
    const s = k / 32;
    const xm = (x0 + x1) / 2;
    return {
      x: (1 - s) ** 3 * x0 + 3 * (1 - s) ** 2 * s * xm + 3 * (1 - s) * s ** 2 * xm + s ** 3 * x1,
      y: (1 - s) ** 3 * y0 + 3 * (1 - s) ** 2 * s * y0 + 3 * (1 - s) * s ** 2 * y1 + s ** 3 * y1,
    };
  });
const datasets = nodes.map((n) => ({
  label: n.label,
  data: [...curve(n.parent ? n.parent.xEnd : 0, n.parent ? n.parent.y : 0, n.xStart, n.y), { x: n.xEnd, y: n.y }],
  showLine: true,
  borderColor: t.palette[n.branch],
  borderWidth: lineWidth(n.depth),
  borderCapStyle: "round",
  borderJoinStyle: "round",
  pointRadius: 0,
  pointHitRadius: 6,
  order: 1,
}));
datasets.push({
  label: rootLabel,
  data: [{ x: 0, y: 0 }],
  backgroundColor: t.ink,
  borderWidth: 0,
  pointRadius: rootRadius,
  pointHoverRadius: rootRadius,
  order: 0,
});

// Scales: x in CSS px of the plot area, so measured label widths match the lines; y in slots
const halfWidth = Math.max((window.ANYPLOT_SIZE.width - 2 * PAD) / 2, ...nodes.map((n) => Math.abs(n.xEnd) + LABEL_PAD));
const halfHeight = Math.max(1, ...nodes.map((n) => Math.abs(n.y))) + 0.9;

// Labels: text sits on its own line, growing away from the center on each side
const labelPlugin = {
  id: "mindmapLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "bottom";
    nodes.forEach((n) => {
      ctx.font = fontOf(n.depth);
      ctx.textAlign = n.side > 0 ? "left" : "right";
      ctx.fillText(
        n.label,
        scales.x.getPixelForValue(n.xStart + n.side * LABEL_PAD),
        scales.y.getPixelForValue(n.y) - lineWidth(n.depth) / 2 - 4,
      );
    });
    ctx.font = ROOT_FONT;
    ctx.fillStyle = t.pageBg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    rootLines.forEach((line, i) => {
      ctx.fillText(line, scales.x.getPixelForValue(0), scales.y.getPixelForValue(0) + (i - (rootLines.length - 1) / 2) * 30);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: PAD },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "mindmap-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 8 },
      },
      legend: { display: false },
      tooltip: { callbacks: { title: () => "", label: (c) => c.dataset.label } },
    },
    scales: {
      x: { type: "linear", display: false, min: -halfWidth, max: halfWidth },
      y: { type: "linear", display: false, min: -halfHeight, max: halfHeight },
    },
  },
});
