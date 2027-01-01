// anyplot.ai
// venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ScatterChart } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const CENTER_DIST = 1.18; // distance between circle centres, in radii (symmetric layout)
const NAME_BAND = 0.22; // room above and below the circles for the category names, in radii
const FILL_OPACITY = 0.2;
const ITEM_FONT = 16;
const NAME_FONT = 22;
const CHAR_W = 0.55; // average glyph width as a share of the font size
const LABEL_PAD = 5; // px kept free around each item label
const GRID_STEP = 6; // px between candidate label positions
const SEP_ENOUGH = 18; // px gap between labels of one zone beyond which centrality wins
const TITLE = "venn-labeled-items · javascript · muix · anyplot.ai";
const TITLE_H = 90;
const MARGIN = { top: 8, right: 24, bottom: 16, left: 24 };

// Columns: set these to your data's column names
const ITEM = "Beverage"; // role: item
const CIRCLE_A = "Pretentious"; // role: circle_a
const CIRCLE_B = "Delicious"; // role: circle_b
const CIRCLE_C = "Affordable"; // role: circle_c

// Data: replace this block with your own records, one object per row;
// each circle column says whether the item belongs to that circle
const data = [
  { [ITEM]: "Kombucha", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Matcha Latte", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: false },
  { [ITEM]: "Oat Milk Latte", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Cold Brew", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Flat White", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Sparkling Water", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Energy Drink", [CIRCLE_A]: true, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Espresso", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Cappuccino", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: false },
  { [ITEM]: "Diner Coffee", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: true },
  { [ITEM]: "Green Tea", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: true },
  { [ITEM]: "Orange Juice", [CIRCLE_A]: false, [CIRCLE_B]: true, [CIRCLE_C]: true },
  { [ITEM]: "Tap Water", [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Herbal Tea", [CIRCLE_A]: false, [CIRCLE_B]: false, [CIRCLE_C]: true },
  { [ITEM]: "Chai", [CIRCLE_A]: true, [CIRCLE_B]: true, [CIRCLE_C]: true },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ITEM] != null);
const circles = [CIRCLE_A, CIRCLE_B, CIRCLE_C];
const zoneMask = rows.map((d) => circles.reduce((m, name, i) => (d[name] ? m | (1 << i) : m), 0));

// Symmetric three-circle layout in px of the drawing area: equal radii, the
// centres on an equilateral triangle, the whole figure centred
const PLOT_W = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const PLOT_H = window.ANYPLOT_SIZE.height - TITLE_H - MARGIN.top - MARGIN.bottom;
const NAME_W = Math.max(...circles.map((name) => name.length)) * NAME_FONT * CHAR_W;
const R = Math.min(
  PLOT_H / (2 + (CENTER_DIST * Math.sqrt(3)) / 2 + 2 * NAME_BAND),
  (PLOT_W - 2 * (48 + NAME_W)) / (2 + CENTER_DIST),
);
const triangle = [
  { x: 0, y: (-CENTER_DIST * R) / Math.sqrt(3) },
  { x: (-CENTER_DIST * R) / 2, y: (CENTER_DIST * R) / (2 * Math.sqrt(3)) },
  { x: (CENTER_DIST * R) / 2, y: (CENTER_DIST * R) / (2 * Math.sqrt(3)) },
];
const yShift = PLOT_H / 2 - (triangle[0].y - R + triangle[1].y + R) / 2;
const centers = circles.map((_, i) => ({ x: PLOT_W / 2 + triangle[i].x, y: triangle[i].y + yShift }));
const figureCenter = { x: PLOT_W / 2, y: centers.reduce((s, c) => s + c.y, 0) / Math.max(1, centers.length) };

// Category names on each circle's outer side, pointing away from the centre
const nameBoxes = circles.map((name, i) => {
  const dx = centers[i].x - figureCenter.x;
  const dy = centers[i].y - figureCenter.y;
  const len = Math.hypot(dx, dy) || 1;
  const [ux, uy] = [dx / len, dy / len];
  const w = name.length * NAME_FONT * CHAR_W;
  const reach = R + 28 + (w / 2) * Math.abs(ux) + (NAME_FONT / 2) * Math.abs(uy);
  return { name, x: centers[i].x + ux * reach, y: centers[i].y + uy * reach, w: w + 2 * LABEL_PAD, h: NAME_FONT + 2 * LABEL_PAD };
});

// Candidate label positions: a px grid, each point with its zone (bit mask of
// the circles containing it) and its distance to the nearest circle edge
const candidates = [];
for (let x = 0; x <= PLOT_W; x += GRID_STEP) {
  for (let y = 0; y <= PLOT_H; y += GRID_STEP) {
    const dists = centers.map((c) => Math.hypot(x - c.x, y - c.y));
    candidates.push({
      x,
      y,
      mask: dists.reduce((m, d, i) => (d < R ? m | (1 << i) : m), 0),
      clearance: Math.min(...dists.map((d) => Math.abs(d - R))),
    });
  }
}

// Greedy placement, item by item: the label box must lie wholly inside its
// zone; among those spots it keeps clear of the labels already in that zone
// (and of the category names, for outside items), then prefers the zone's interior.
const placed = [];
rows.forEach((row, k) => {
  const mask = zoneMask[k];
  const w = String(row[ITEM]).length * ITEM_FONT * CHAR_W + 2 * LABEL_PAD;
  const h = ITEM_FONT + 2 * LABEL_PAD;
  const rivals = [...placed.filter((p) => p.mask === mask), ...(mask === 0 ? nameBoxes : [])];
  let best = null;
  candidates.forEach((c) => {
    if (c.mask !== mask || c.x - w / 2 < 0 || c.x + w / 2 > PLOT_W || c.y - h / 2 < 0 || c.y + h / 2 > PLOT_H) return;
    const probes = [[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2], [w / 2, h / 2], [0, -h / 2], [0, h / 2], [-w / 2, 0], [w / 2, 0]];
    const fits = probes.every(([ox, oy]) =>
      centers.every((ctr, i) => Math.hypot(c.x + ox - ctr.x, c.y + oy - ctr.y) < R === Boolean(mask & (1 << i))),
    );
    if (!fits) return;
    const gap = Math.min(
      Infinity,
      ...rivals.map((p) => Math.max(Math.abs(p.x - c.x) - (p.w + w) / 2, Math.abs(p.y - c.y) - (p.h + h) / 2)),
    );
    const score = Math.min(gap, SEP_ENOUGH) * 1000 + c.clearance;
    if (best == null || score > best.score) best = { x: c.x, y: c.y, score };
  });
  const fallback = candidates.filter((c) => c.mask === mask).sort((a, b) => b.clearance - a.clearance)[0] ?? { x: PLOT_W / 2, y: PLOT_H / 2 };
  placed.push({ label: row[ITEM], mask, w, h, ...(best ?? fallback) });
});

// Item ink: the zone's fill seen through the translucent circles over the
// page, then dark or light text by that blend's luminance
const [pageRgb, ...paletteRgb] = [t.pageBg, ...t.palette].map((hex) => [16, 8, 0].map((s) => (parseInt(hex.slice(1), 16) >> s) & 255));
const zoneInk = new Map(
  [...new Set(zoneMask)].map((m) => {
    const blend = circles.reduce(
      (acc, _, i) => (m & (1 << i) ? acc.map((v, c) => v + (paletteRgb[i][c] - v) * FILL_OPACITY) : acc),
      pageRgb,
    );
    const [r, g, b] = blend.map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return [m, 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.2 ? "#1A1A17" : "#FAF8F1"];
  }),
);

const zoneCount = new Set(zoneMask).size;
const SUBTITLE = `A taxonomy of ${rows.length} ${ITEM.toLowerCase()}s across ${circles.length} traits and ${zoneCount} zones`;

// Every drawn mark is a scatter series point at its px position: one point per
// circle, per category name and per item. The marker slot turns each point
// into the circle, the name or the label that its series stands for.
const series = [
  ...circles.map((name, i) => ({
    id: `circle-${name}`,
    type: "scatter",
    color: t.palette[i],
    label: name,
    markerSize: R,
    valueFormatter: () => `${rows.filter((d) => d[name]).length} of ${rows.length} ${ITEM.toLowerCase()}s`,
    data: [{ id: name, x: centers[i].x, y: centers[i].y }],
  })),
  {
    id: "names",
    type: "scatter",
    color: t.ink,
    label: "Trait",
    valueFormatter: (_, { dataIndex }) => nameBoxes[dataIndex].name,
    data: nameBoxes.map((b) => ({ id: b.name, x: b.x, y: b.y })),
  },
  {
    id: "items",
    type: "scatter",
    color: t.ink,
    label: ITEM,
    valueFormatter: (_, { dataIndex }) => {
      const traits = circles.filter((name) => rows[dataIndex][name]);
      return `${placed[dataIndex].label}: ${traits.length ? traits.join(" + ") : "no trait"}`;
    },
    data: placed.map((p) => ({ id: p.label, x: p.x, y: p.y })),
  },
];

function VennMark({ seriesId, dataIndex, x, y, color }) {
  if (seriesId === "names") {
    return (
      <text x={x} y={y} textAnchor="middle" dominantBaseline="middle" fontSize={NAME_FONT} fontWeight={700} letterSpacing={1} fill={color}>
        {nameBoxes[dataIndex].name.toUpperCase()}
      </text>
    );
  }
  if (seriesId === "items") {
    return (
      <text x={x} y={y} textAnchor="middle" dominantBaseline="central" fontSize={ITEM_FONT} fill={zoneInk.get(placed[dataIndex].mask)}>
        {placed[dataIndex].label}
      </text>
    );
  }
  return <circle cx={x} cy={y} r={R} fill={color} fillOpacity={FILL_OPACITY} stroke={color} strokeWidth={2.5} />;
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, padding: "18px 36px 0", boxSizing: "border-box" }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</div>
        <div style={{ fontSize: 20, fontStyle: "italic", fontFamily: "Georgia, 'Times New Roman', serif", color: t.inkSoft, lineHeight: 1.2, marginTop: 8 }}>
          {SUBTITLE}
        </div>
      </div>
      <ScatterChart
        width={width}
        height={height - TITLE_H}
        series={series}
        slots={{ marker: VennMark }}
        hideLegend
        skipAnimation
        margin={MARGIN}
        xAxis={[{ id: "px-x", min: 0, max: PLOT_W, position: "none" }]}
        yAxis={[{ id: "px-y", min: 0, max: PLOT_H, reverse: true, position: "none" }]}
      />
    </div>
  );
}
