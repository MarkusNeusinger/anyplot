// anyplot.ai
// mindmap-basic: Mind Map with Colored Branches
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
const LEVEL_FONT = [24, 19, 16, 14]; // label size by depth: center, main branch, sub-idea, keyword
const LEVEL_WIDTH = [13, 7, 4, 2.2]; // line width by depth, thinner at each level
const LEVEL_SPAN = [120, 70, 56, 48]; // horizontal reach of the curve into each depth
const LABEL_PAD = 10;
// a cubic curve with horizontal tangents, drawn as a band whose width tapers from w0 to w1
const taperedCurve = (x0, y0, x1, y1, w0, w1) => {
  const mx = (x0 + x1) / 2;
  const top = [];
  const bottom = [];
  for (let k = 0; k <= 32; k++) {
    const s = k / 32;
    const u = 1 - s;
    const x = u * u * u * x0 + 3 * u * u * s * mx + 3 * u * s * s * mx + s * s * s * x1;
    const y = u * u * u * y0 + 3 * u * u * s * y0 + 3 * u * s * s * y1 + s * s * s * y1;
    const dx = 3 * u * u * (mx - x0) + 3 * s * s * (x1 - mx);
    const dy = 6 * u * s * (y1 - y0);
    const len = Math.hypot(dx, dy) || 1;
    const half = (w0 + (w1 - w0) * s) / 2;
    top.push([x - (dy / len) * half, y + (dx / len) * half]);
    bottom.push([x + (dy / len) * half, y - (dx / len) * half]);
  }
  return top.concat(bottom.reverse());
};

// Columns: set these to your data's column names
const NODE = "node"; // role: node
const PARENT = "parent"; // role: parent
const LABEL = "label"; // role: label
const SIBLING_ORDER = "sibling_order"; // role: sibling_order

// Data: replace this block with your own records, one object per row
const data = [
  { [NODE]: "house", [PARENT]: null, [LABEL]: "Build a family house", [SIBLING_ORDER]: null },
  { [NODE]: "design", [PARENT]: "house", [LABEL]: "Design", [SIBLING_ORDER]: 1 },
  { [NODE]: "floor_plan", [PARENT]: "design", [LABEL]: "Floor plan", [SIBLING_ORDER]: 1 },
  { [NODE]: "living", [PARENT]: "floor_plan", [LABEL]: "Open living area", [SIBLING_ORDER]: 1 },
  { [NODE]: "bedrooms", [PARENT]: "floor_plan", [LABEL]: "Three bedrooms", [SIBLING_ORDER]: 2 },
  { [NODE]: "elevations", [PARENT]: "design", [LABEL]: "Elevations", [SIBLING_ORDER]: 2 },
  { [NODE]: "materials", [PARENT]: "design", [LABEL]: "Material schedule", [SIBLING_ORDER]: 3 },
  { [NODE]: "permits", [PARENT]: "house", [LABEL]: "Permits", [SIBLING_ORDER]: 2 },
  { [NODE]: "zoning", [PARENT]: "permits", [LABEL]: "Zoning check", [SIBLING_ORDER]: 1 },
  { [NODE]: "building_permit", [PARENT]: "permits", [LABEL]: "Building permit", [SIBLING_ORDER]: 2 },
  { [NODE]: "inspections", [PARENT]: "permits", [LABEL]: "Inspections", [SIBLING_ORDER]: 3 },
  { [NODE]: "insp_footing", [PARENT]: "inspections", [LABEL]: "Footing", [SIBLING_ORDER]: 1 },
  { [NODE]: "insp_framing", [PARENT]: "inspections", [LABEL]: "Framing", [SIBLING_ORDER]: 2 },
  { [NODE]: "insp_final", [PARENT]: "inspections", [LABEL]: "Final sign-off", [SIBLING_ORDER]: 3 },
  { [NODE]: "site", [PARENT]: "house", [LABEL]: "Site & foundation", [SIBLING_ORDER]: 3 },
  { [NODE]: "survey", [PARENT]: "site", [LABEL]: "Land survey", [SIBLING_ORDER]: 1 },
  { [NODE]: "excavation", [PARENT]: "site", [LABEL]: "Excavation", [SIBLING_ORDER]: 2 },
  { [NODE]: "footings", [PARENT]: "site", [LABEL]: "Footings", [SIBLING_ORDER]: 3 },
  { [NODE]: "slab", [PARENT]: "site", [LABEL]: "Concrete slab", [SIBLING_ORDER]: 4 },
  { [NODE]: "structure", [PARENT]: "house", [LABEL]: "Structure", [SIBLING_ORDER]: 4 },
  { [NODE]: "framing", [PARENT]: "structure", [LABEL]: "Timber framing", [SIBLING_ORDER]: 1 },
  { [NODE]: "walls", [PARENT]: "framing", [LABEL]: "Wall studs", [SIBLING_ORDER]: 1 },
  { [NODE]: "joists", [PARENT]: "framing", [LABEL]: "Floor joists", [SIBLING_ORDER]: 2 },
  { [NODE]: "roof", [PARENT]: "structure", [LABEL]: "Roof trusses", [SIBLING_ORDER]: 2 },
  { [NODE]: "openings", [PARENT]: "structure", [LABEL]: "Windows & doors", [SIBLING_ORDER]: 3 },
  { [NODE]: "services", [PARENT]: "house", [LABEL]: "Services", [SIBLING_ORDER]: 5 },
  { [NODE]: "plumbing", [PARENT]: "services", [LABEL]: "Plumbing", [SIBLING_ORDER]: 1 },
  { [NODE]: "electrical", [PARENT]: "services", [LABEL]: "Electrical", [SIBLING_ORDER]: 2 },
  { [NODE]: "panel", [PARENT]: "electrical", [LABEL]: "Main panel", [SIBLING_ORDER]: 1 },
  { [NODE]: "wiring", [PARENT]: "electrical", [LABEL]: "Rough-in wiring", [SIBLING_ORDER]: 2 },
  { [NODE]: "hvac", [PARENT]: "services", [LABEL]: "Heat pump", [SIBLING_ORDER]: 3 },
  { [NODE]: "finishes", [PARENT]: "house", [LABEL]: "Finishes", [SIBLING_ORDER]: 6 },
  { [NODE]: "drywall", [PARENT]: "finishes", [LABEL]: "Drywall", [SIBLING_ORDER]: 1 },
  { [NODE]: "flooring", [PARENT]: "finishes", [LABEL]: "Oak flooring", [SIBLING_ORDER]: 2 },
  { [NODE]: "kitchen", [PARENT]: "finishes", [LABEL]: "Kitchen fit-out", [SIBLING_ORDER]: 3 },
  { [NODE]: "paint", [PARENT]: "finishes", [LABEL]: "Interior paint", [SIBLING_ORDER]: 4 },
];

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));
const W = chart.getWidth();
const H = chart.getHeight();

// tree structure: children in sibling_order (data order where it is missing)
const rows = data.filter((d) => d[NODE] != null);
const ids = new Set(rows.map((d) => d[NODE]));
const isRoot = (d) => d[PARENT] == null || d[PARENT] === "" || !ids.has(d[PARENT]);
const root = rows.find(isRoot);
const children = new Map(rows.map((d) => [d[NODE], []]));
rows.forEach((d, i) => {
  if (d !== root && !isRoot(d)) children.get(d[PARENT]).push({ d, i });
});
children.forEach((list) =>
  list.sort((a, b) => (a.d[SIBLING_ORDER] ?? Infinity) - (b.d[SIBLING_ORDER] ?? Infinity) || a.i - b.i),
);
const kids = (id) => children.get(id).map((c) => c.d);

// main branches clockwise: the first half down the right side, the rest up the left side
const mains = kids(root[NODE]);
const nRight = Math.ceil(mains.length / 2);
const sides = [
  { dir: 1, branches: mains.slice(0, nRight).map((d, b) => ({ d, b })) },
  { dir: -1, branches: mains.slice(nRight).map((d, b) => ({ d, b: b + nRight })).reverse() },
];

// label widths, measured in the font the chart draws with
const measureCtx = document.createElement("canvas").getContext("2d");
const textWidth = (text, size, weight) => {
  measureCtx.font = `${weight} ${size}px ${FONT}`;
  return measureCtx.measureText(text).width;
};

// node records in depth-first order per side, leaves stacked top to bottom
const nodes = [];
const rootLabel = root[LABEL] ?? String(root[NODE]);
const rootHalfW = textWidth(rootLabel, LEVEL_FONT[0], 700) / 2 + 26;
const rootHalfH = LEVEL_FONT[0] * 0.5 + 20;
const top = 80;
const bottom = H - 36;
sides.forEach((side) => {
  const order = [];
  const stack = side.branches.map((m) => ({ d: m.d, depth: 1, branch: m.b, parent: null })).reverse();
  while (stack.length) {
    const n = stack.pop();
    n.label = n.d[LABEL] ?? String(n.d[NODE]);
    n.kids = [];
    if (n.parent) n.parent.kids.push(n);
    order.push(n);
    kids(n.d[NODE])
      .map((d) => ({ d, depth: n.depth + 1, branch: n.branch, parent: n }))
      .reverse()
      .forEach((c) => stack.push(c));
  }
  // vertical: one slot per leaf, half a slot extra between main branches
  let slot = 0;
  order.forEach((n, k) => {
    if (n.depth === 1 && k > 0) slot += 0.6;
    if (n.kids.length === 0) n.slot = slot++;
  });
  const step = Math.min(64, (bottom - top) / Math.max(1, slot - 1));
  const offset = top + (bottom - top - step * (slot - 1)) / 2;
  [...order].reverse().forEach((n) => {
    n.y = n.kids.length ? (n.kids[0].y + n.kids[n.kids.length - 1].y) / 2 : offset + n.slot * step;
  });
  // horizontal: each idea starts where its parent's label line ends
  order.forEach((n) => {
    const lvl = Math.min(n.depth, LEVEL_FONT.length - 1);
    n.size = LEVEL_FONT[lvl];
    n.weight = n.depth === 1 ? 700 : 400;
    n.width = LEVEL_WIDTH[lvl];
    n.from = n.parent ? [n.parent.end, n.parent.y] : [W / 2, H / 2];
    n.fromWidth = n.parent ? n.parent.width : LEVEL_WIDTH[0];
    n.x = n.parent ? n.parent.end + side.dir * LEVEL_SPAN[lvl] : W / 2 + side.dir * (rootHalfW + LEVEL_SPAN[0]);
    n.end = n.x + side.dir * (textWidth(n.label, n.size, n.weight) + 2 * LABEL_PAD);
    n.dir = side.dir;
    nodes.push(n);
  });
});

// shift the whole map vertically so the center topic sits level with its branches
const branchMid = (Math.min(...nodes.map((n) => n.y)) + Math.max(...nodes.map((n) => n.y))) / 2;
const cy = nodes.length ? branchMid : H / 2;
nodes.forEach((n) => {
  if (!n.parent) n.from = [W / 2, cy];
});

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "mindmap-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500, fontFamily: FONT },
  },
  tooltip: { trigger: "item", formatter: (p) => p.data.path },
  series: [
    {
      type: "custom",
      coordinateSystem: "none",
      data: nodes.map((n, i) => {
        const path = [];
        for (let p = n; p; p = p.parent) path.unshift(p.label);
        return { value: i, path: [rootLabel, ...path].join(" → ") };
      }),
      renderItem: (params) => {
        const n = nodes[params.dataIndex];
        const color = t.palette[n.branch % t.palette.length];
        return {
          type: "group",
          children: [
            {
              type: "polygon",
              shape: { points: taperedCurve(n.from[0], n.from[1], n.x, n.y, n.fromWidth, n.width) },
              style: { fill: color },
            },
            {
              type: "line",
              shape: { x1: n.x, y1: n.y, x2: n.end, y2: n.y },
              style: { stroke: color, lineWidth: n.width, lineCap: "round" },
            },
            {
              type: "text",
              x: n.x + n.dir * LABEL_PAD,
              y: n.y - n.width / 2 - 4,
              style: {
                text: n.label,
                fill: t.ink,
                font: `${n.weight} ${n.size}px ${FONT}`,
                align: n.dir > 0 ? "left" : "right",
                verticalAlign: "bottom",
              },
            },
          ],
        };
      },
    },
  ],
  graphic: [
    {
      type: "rect",
      shape: { x: W / 2 - rootHalfW, y: cy - rootHalfH, width: 2 * rootHalfW, height: 2 * rootHalfH, r: rootHalfH },
      style: { fill: t.ink },
      z: 10,
    },
    {
      type: "text",
      x: W / 2,
      y: cy,
      style: {
        text: rootLabel,
        fill: t.pageBg,
        font: `700 ${LEVEL_FONT[0]}px ${FONT}`,
        align: "center",
        verticalAlign: "middle",
      },
      z: 11,
    },
  ],
});
