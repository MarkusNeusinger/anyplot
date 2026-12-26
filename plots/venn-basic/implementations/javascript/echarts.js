// anyplot.ai
// venn-basic: Venn Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SET_A = "English"; // role: set_a
const SET_B = "Spanish"; // role: set_b
const SET_C = "French"; // role: set_c
const SIZE = "Employees"; // role: size

// Data: staff of an invented hotel by the languages they speak.
// Each row counts every employee in the sets it flags, overlaps included.
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 94 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 58 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 49 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 34 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 27 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 19 },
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
const scale = Math.min((width * 0.9) / (maxX - minX), (height * 0.88) / (maxY - minY));
const originX = width / 2 - ((minX + maxX) / 2) * scale;
const originY = height * 0.55 - ((minY + maxY) / 2) * scale;
const centers = unitCenters.map((c) => ({ x: originX + c.x * scale, y: originY + c.y * scale }));
const radii = unitRadii.map((u) => u * scale);

const FILL_ALPHA = 0.4;
const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};

const TITLE = "venn-basic · javascript · echarts · anyplot.ai";
const titleFontSize = TITLE.length > 67 ? Math.round(22 * (67 / TITLE.length)) : 22;

// Set labels (name over total) stand in the free corner of the diagram's box beside each circle
const meanX = centers.reduce((s, c) => s + c.x, 0) / centers.length;
const meanY = centers.reduce((s, c) => s + c.y, 0) / centers.length;
const boxLeft = originX + minX * scale;
const boxRight = originX + maxX * scale;
const boxTop = originY + minY * scale;
const boxBottom = originY + maxY * scale;
const labelSpot = (i) => {
  const right = centers[i].x >= meanX;
  const bottom = centers[i].y > meanY + 1;
  return {
    x: right ? boxRight : boxLeft,
    y: bottom ? boxBottom : boxTop,
    align: right ? "right" : "left",
    valign: bottom ? "bottom" : "top",
  };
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

const joinNames = (names) =>
  names.length < 2 ? names[0] : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;

// One entry per region: where its count stands, and the sentence its tooltip shows
const regionData = data.map((d) => {
  const group = flagged(d);
  const spot = regionSpot(group);
  const count = exclusive(group);
  const only = group.length < setNames.length ? " only" : "";
  return {
    group,
    value: [spot.x, spot.y, count],
    name: `${joinNames(group)}${only}: ${count} ${SIZE.toLowerCase()}`,
  };
});

const grandTotal = regionData.reduce((s, r) => s + r.value[2], 0);

const nameData = sets.map((set, i) => {
  const spot = labelSpot(i);
  return { value: [spot.x, spot.y, `${set.name}\n${set.total}`], align: spot.align, valign: spot.valign };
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

const labelItem = (params, api) => {
  const spec = nameData[params.dataIndex];
  return {
    type: "text",
    x: api.value(0),
    y: api.value(1),
    style: {
      text: api.value(2),
      fill: t.ink,
      font: "bold 28px sans-serif",
      textAlign: spec.align,
      textVerticalAlign: spec.valign,
      lineHeight: 34,
    },
    z2: 5,
  };
};

const circleItem = (styleOf) => (params, api) => ({
  type: "circle",
  shape: { cx: api.value(0), cy: api.value(1), r: api.value(2) },
  style: styleOf(circleData[params.dataIndex]),
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    subtext: `Hotel staff by the languages they speak, ${grandTotal} altogether`,
    left: "center",
    top: height * 0.03,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: titleFontSize },
    subtextStyle: { color: t.inkSoft, fontSize: 20 },
  },
  tooltip: {
    trigger: "item",
    triggerOn: "none",
    formatter: (p) => p.name,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 18 },
  },
  series: [
    {
      type: "custom",
      name: "fills",
      silent: true,
      coordinateSystem: "none",
      data: circleData,
      renderItem: circleItem((c) => ({ fill: hexToRgba(c.color, FILL_ALPHA) })),
    },
    {
      type: "custom",
      name: "outlines",
      silent: true,
      coordinateSystem: "none",
      data: circleData,
      renderItem: circleItem(() => ({ fill: "none", stroke: t.ink, lineWidth: 2 })),
    },
    { type: "custom", name: "set labels", silent: true, coordinateSystem: "none", data: nameData, renderItem: labelItem },
    { type: "custom", name: "region counts", silent: true, coordinateSystem: "none", data: regionData, renderItem: textItem(26) },
  ],
});

// Hover reads the pointer position, not the shape under it, so every region answers from any side
const zr = chart.getZr();
zr.on("mousemove", (e) => {
  const inside = centers
    .map((c, i) => (Math.hypot(e.offsetX - c.x, e.offsetY - c.y) <= radii[i] ? setNames[i] : null))
    .filter(Boolean);
  const k = regionData.findIndex(
    (r) => r.group.length === inside.length && r.group.every((n) => inside.includes(n)),
  );
  if (k < 0) chart.dispatchAction({ type: "hideTip" });
  else chart.dispatchAction({ type: "showTip", seriesIndex: 3, dataIndex: k, position: [e.offsetX + 16, e.offsetY + 16] });
});
zr.on("globalout", () => chart.dispatchAction({ type: "hideTip" }));
