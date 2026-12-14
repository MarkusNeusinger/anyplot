// anyplot.ai
// venn-basic: Venn Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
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

// Layout in unit space: a circle's area is its set total (r = sqrt(total)) and
// each pair's center distance is chosen so the lens between two circles has the
// area of that pair's inclusive intersection row. The third center follows from
// the two remaining distances.
const lensArea = (r1, r2, d) => {
  if (d >= r1 + r2) return 0;
  if (d <= Math.abs(r1 - r2)) return Math.PI * Math.min(r1, r2) ** 2;
  const a1 = Math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1));
  const a2 = Math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2));
  return (
    r1 * r1 * (a1 - Math.sin(2 * a1) / 2) + r2 * r2 * (a2 - Math.sin(2 * a2) / 2)
  );
};

const pairDistance = (r1, r2, overlap) => {
  let lo = Math.abs(r1 - r2);
  let hi = r1 + r2;
  for (let k = 0; k < 60; k++) {
    const mid = (lo + hi) / 2;
    if (lensArea(r1, r2, mid) > Math.PI * overlap) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
};

const unitRadii = sets.map((s) => Math.sqrt(s.total));
const dist = (i, j) =>
  pairDistance(unitRadii[i], unitRadii[j], inclusive([setNames[i], setNames[j]]));
const unitCenters = [{ x: 0, y: 0 }, { x: dist(0, 1), y: 0 }];
if (sets.length === 3) {
  const [dAB, dAC, dBC] = [dist(0, 1), dist(0, 2), dist(1, 2)];
  const x = (dAB * dAB + dAC * dAC - dBC * dBC) / (2 * dAB);
  unitCenters.push({ x, y: Math.sqrt(Math.max(0, dAC * dAC - x * x)) });
}

// Fit the diagram into the square canvas, below the title
const minX = Math.min(...unitCenters.map((c, i) => c.x - unitRadii[i]));
const maxX = Math.max(...unitCenters.map((c, i) => c.x + unitRadii[i]));
const minY = Math.min(...unitCenters.map((c, i) => c.y - unitRadii[i]));
const maxY = Math.max(...unitCenters.map((c, i) => c.y + unitRadii[i]));
const scale = Math.min((width * 0.74) / (maxX - minX), (height * 0.7) / (maxY - minY));
const originX = width / 2 - ((minX + maxX) / 2) * scale;
const originY = height * 0.54 - ((minY + maxY) / 2) * scale;
const centers = unitCenters.map((c) => ({ x: originX + c.x * scale, y: originY + c.y * scale }));
const radii = unitRadii.map((u) => u * scale);

const OVERLAP_ALPHA = 0.55;
const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};

const TITLE = "venn-basic · javascript · echarts · anyplot.ai";
const titleFontSize = TITLE.length > 67 ? Math.round(22 * (67 / TITLE.length)) : 22;

// Set labels sit outside their circle, pointing away from the diagram's middle
const meanX = centers.reduce((s, c) => s + c.x, 0) / centers.length;
const meanY = centers.reduce((s, c) => s + c.y, 0) / centers.length;
const labelSpot = (i) => {
  const dx = centers[i].x - meanX;
  const dy = centers[i].y - meanY;
  const len = Math.hypot(dx, dy) || 1;
  const reach = radii[i] + 60;
  return { x: centers[i].x + (dx / len) * reach, y: centers[i].y + (dy / len) * reach };
};

// Region label spot: the grid point of the region farthest from every circle edge
const regionSpot = (group) => {
  const inside = group.map((n) => setNames.indexOf(n));
  let best = { x: width / 2, y: height / 2, margin: -Infinity };
  for (let x = 0; x <= width; x += 8) {
    for (let y = 0; y <= height; y += 8) {
      let margin = Infinity;
      centers.forEach((c, i) => {
        const signed = radii[i] - Math.hypot(x - c.x, y - c.y);
        margin = Math.min(margin, inside.includes(i) ? signed : -signed);
      });
      if (margin > best.margin) best = { x, y, margin };
    }
  }
  return best;
};

const circleData = sets.map((set, i) => ({
  value: [centers[i].x, centers[i].y, radii[i]],
  name: set.name,
  color: set.color,
}));

const countData = data.map((d) => {
  const group = flagged(d);
  const spot = regionSpot(group);
  return { value: [spot.x, spot.y, exclusive(group)] };
});

const nameData = sets.map((set, i) => {
  const spot = labelSpot(i);
  return { value: [spot.x, spot.y, `${set.name}\n${set.total}`] };
});

const textItem = (fontSize) => (params, api) => ({
  type: "text",
  x: api.value(0),
  y: api.value(1),
  style: {
    text: String(api.value(2)),
    fill: t.ink,
    stroke: t.pageBg,
    lineWidth: 3,
    font: `bold ${fontSize}px sans-serif`,
    textAlign: "center",
    textVerticalAlign: "middle",
    lineHeight: 32,
  },
  z2: 5,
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
  series: [
    {
      type: "custom",
      name: "sets",
      coordinateSystem: "none",
      data: circleData,
      renderItem: (params, api) => ({
        type: "circle",
        shape: { cx: api.value(0), cy: api.value(1), r: api.value(2) },
        style: {
          fill: hexToRgba(circleData[params.dataIndex].color, OVERLAP_ALPHA),
          stroke: t.pageBg,
          lineWidth: 4,
        },
      }),
    },
    { type: "custom", name: "set labels", coordinateSystem: "none", data: nameData, renderItem: textItem(28) },
    { type: "custom", name: "region counts", coordinateSystem: "none", data: countData, renderItem: textItem(26) },
  ],
});
