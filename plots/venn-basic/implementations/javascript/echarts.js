// anyplot.ai
// venn-basic: Venn Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SET_A = "Python"; // role: set_a
const SET_B = "JavaScript"; // role: set_b
const SET_C = "SQL"; // role: set_c
const SIZE = "size"; // role: size

// Data: primary programming languages in a software-engineer skills survey.
// Each row counts every engineer in the sets it flags, overlaps included.
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 120 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 100 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 90 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 45 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 35 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 30 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 15 },
];

// Plot: reads only data and the constants above
const setNames = [SET_A, SET_B, SET_C].filter((n) => n in data[0]);
const flagged = (d) => setNames.filter((n) => d[n]);

// Inclusive size of the row that flags exactly this group of sets
const inclusive = (group) => {
  const row = data.find((d) => {
    const f = flagged(d);
    return f.length === group.length && group.every((n) => f.includes(n));
  });
  return row ? row[SIZE] : 0;
};

// Exclusive count of a group by inclusion-exclusion over the supersets
const exclusive = (group) => {
  const others = setNames.filter((n) => !group.includes(n));
  let total = 0;
  for (let mask = 0; mask < 1 << others.length; mask++) {
    const extra = others.filter((_, i) => mask & (1 << i));
    total += (extra.length % 2 ? -1 : 1) * inclusive([...group, ...extra]);
  }
  return total;
};

const sets = setNames.map((name, i) => ({
  name,
  total: inclusive([name]),
  color: t.palette[i],
}));

// Symmetric layout: centers sit on a small circle around the canvas center.
// Each circle's radius scales with sqrt(set total / average total), so the
// circle areas follow the set sizes.
const cx = width / 2;
const cy = height / 2;
const r = Math.min(width, height) * 0.22;
const centerOffset = r * 0.62;
const avgTotal = sets.reduce((s, d) => s + d.total, 0) / sets.length;
const angles = sets.length === 2 ? [180, 0] : [150, 30, 270];
const radii = sets.map((s) => r * Math.sqrt(s.total / avgTotal));

const polar = (angleDeg, radius) => ({
  x: cx + radius * Math.cos((angleDeg * Math.PI) / 180),
  y: cy - radius * Math.sin((angleDeg * Math.PI) / 180),
});

const OVERLAP_ALPHA = 0.55;
const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};

const TITLE = "venn-basic · javascript · echarts · anyplot.ai";
const titleFontSize = TITLE.length > 67 ? Math.round(22 * (67 / TITLE.length)) : 22;

const circles = sets.map((set, i) => {
  const c = polar(angles[i], centerOffset);
  return {
    type: "circle",
    shape: { cx: c.x, cy: c.y, r: radii[i] },
    style: { fill: hexToRgba(set.color, OVERLAP_ALPHA), stroke: t.pageBg, lineWidth: 4 },
    z: 2,
  };
});

const setLabels = sets.map((set, i) => {
  const pos = polar(angles[i], centerOffset + radii[i] + 70);
  return {
    type: "text",
    left: pos.x,
    top: pos.y,
    style: {
      text: `${set.name}\n${set.total}`,
      fill: t.ink,
      stroke: t.pageBg,
      lineWidth: 3,
      font: "bold 28px sans-serif",
      textAlign: "center",
      textVerticalAlign: "middle",
      lineHeight: 32,
    },
    z: 5,
  };
});

// One label per region: a set alone sits along its own direction, a pair
// opposite the set it excludes, the all-sets region at the center.
const regionPosition = (group) => {
  if (group.length === sets.length) return { x: cx, y: cy };
  if (group.length === 1) {
    const i = setNames.indexOf(group[0]);
    return polar(angles[i], centerOffset + radii[i] * 0.45);
  }
  const idx = group.map((n) => setNames.indexOf(n));
  const third = setNames.findIndex((_, i) => !idx.includes(i));
  const mean = (idx.reduce((s, i) => s + radii[i], 0) / idx.length) * 0.75;
  return polar(angles[third] + 180, mean);
};

const regionLabels = data.map((d) => {
  const group = flagged(d);
  const pos = regionPosition(group);
  return {
    type: "text",
    left: pos.x,
    top: pos.y,
    style: {
      text: String(exclusive(group)),
      fill: t.ink,
      stroke: t.pageBg,
      lineWidth: 3,
      font: "bold 26px sans-serif",
      textAlign: "center",
      textVerticalAlign: "middle",
    },
    z: 5,
  };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    left: "center",
    top: height * 0.04,
    textStyle: { color: t.ink, fontSize: titleFontSize },
  },
  graphic: { elements: [...circles, ...setLabels, ...regionLabels] },
});
