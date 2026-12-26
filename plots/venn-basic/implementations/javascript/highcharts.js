// anyplot.ai
// venn-basic: Venn Diagram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const mount = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SET_A = "Hiking"; // role: set_a
const SET_B = "Cycling"; // role: set_b
const SET_C = "Swimming"; // role: set_c
const SIZE = "size"; // role: size

// Data: outdoor-activity survey of 225 respondents, one row per set and per overlap
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 120 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 95 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 80 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 35 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 25 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 20 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 10 },
];

// Plot
// Sets present in the data; a column that is absent or all false is no set
const sets = [SET_A, SET_B, SET_C].filter((s) => data.some((d) => d[s]));
const n = sets.length;
const popcount = (m) => sets.filter((_, i) => m & (1 << i)).length;

// Inclusive size of a combination of sets (bitmask over `sets`)
const inclusive = (mask) =>
  data
    .filter((d) => sets.every((s, i) => Boolean(d[s]) === Boolean(mask & (1 << i))))
    .reduce((sum, d) => sum + d[SIZE], 0);

// Exclusive size of a region: inclusion-exclusion over its supersets
const exclusive = (mask) => {
  let total = 0;
  for (let s = mask; s < 1 << n; s++) {
    if ((s & mask) === mask) total += (-1) ** (popcount(s) - popcount(mask)) * inclusive(s);
  }
  return total;
};

// Display name of a region, as the tooltip shows it
const regionName = (mask) => {
  const names = sets.filter((_, i) => mask & (1 << i));
  const joined = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
  return popcount(mask) < n ? `${joined} only` : joined;
};

// Area of the lens where two circles of radii r1, r2 at distance d overlap
const lensArea = (d, r1, r2) => {
  if (d >= r1 + r2) return 0;
  if (d <= Math.abs(r1 - r2)) return Math.PI * Math.min(r1, r2) ** 2;
  const k1 = r1 * r1 * Math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1));
  const k2 = r2 * r2 * Math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2));
  return k1 + k2 - 0.5 * Math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2));
};

// Plot box: the chart below its title and subtitle, in CSS px; data coordinates are px from its top-left
const margin = { top: 100, right: 0, bottom: 10, left: 0 };
const plotW = mount.width - margin.left - margin.right;
const plotH = mount.height - margin.top - margin.bottom;

// Circle area = set size (unit scale); each pair is placed so its whole overlap has the area of its shared count
const sizes = sets.map((_, i) => inclusive(1 << i));
const unitR = sizes.map((s) => Math.sqrt(s / Math.PI));
const pairDist = (i, j) => {
  const target = inclusive((1 << i) | (1 << j));
  let lo = Math.abs(unitR[i] - unitR[j]);
  let hi = unitR[i] + unitR[j];
  for (let k = 0; k < 60; k++) {
    const mid = (lo + hi) / 2;
    if (lensArea(mid, unitR[i], unitR[j]) > target) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
};

// Centers: the first two side by side, the third placed from its two distances (below them)
const d01 = n > 1 ? pairDist(0, 1) : 0;
const unitCenters = [{ x: 0, y: 0 }];
if (n > 1) unitCenters.push({ x: d01, y: 0 });
if (n > 2) {
  const d02 = pairDist(0, 2);
  const d12 = pairDist(1, 2);
  const x = (d01 * d01 + d02 * d02 - d12 * d12) / (2 * d01);
  unitCenters.push({ x, y: Math.sqrt(Math.max(0, d02 * d02 - x * x)) });
}

// Scale the layout so the circles span 90 % of the width (and still fit the height), then center it
const extent = (axis, sign) => Math.max(...unitCenters.map((c, i) => sign * c[axis] + unitR[i]));
const left = -extent("x", -1);
const right = extent("x", 1);
const top = -extent("y", -1);
const bottom = extent("y", 1);
const scale = Math.min((0.9 * mount.width) / (right - left), plotH / (bottom - top));
const radii = unitR.map((r) => r * scale);
const centers = unitCenters.map((c) => ({
  x: plotW / 2 + (c.x - (left + right) / 2) * scale,
  y: plotH / 2 + (c.y - (top + bottom) / 2) * scale,
}));

// Label spot of a region: the grid point deepest inside it (farthest from every circle edge)
const regionSpot = (mask) => {
  let best = { x: plotW / 2, y: plotH / 2, depth: -Infinity };
  for (let x = 0; x < plotW; x += 4) {
    for (let y = 0; y < plotH; y += 4) {
      let depth = Infinity;
      centers.forEach((c, i) => {
        const signed = radii[i] - Math.hypot(x - c.x, y - c.y);
        depth = Math.min(depth, mask & (1 << i) ? signed : -signed);
      });
      if (depth > best.depth) best = { x, y, depth };
    }
  }
  return best;
};

// Fills first, outlines in front of them: one point per circle, radius in px
const circleSeries = (name, marker) => ({
  name,
  type: "scatter",
  clip: false,
  enableMouseTracking: false,
  data: centers.map((c, i) => ({ x: c.x, y: c.y, marker: { symbol: "circle", radius: radii[i], ...marker(i) } })),
});

// Set names and totals stand in the free corner beside each circle; region counts sit inside their regions
const meanX = centers.reduce((a, c) => a + c.x, 0) / n;
const meanY = centers.reduce((a, c) => a + c.y, 0) / n;
const nameLabels = centers.map((c, i) => {
  const onRight = c.x >= meanX && (n > 1 || i > 0);
  const atBottom = c.y > meanY;
  return {
    x: onRight ? plotW - 24 : 24,
    y: atBottom ? plotH - 24 : 8,
    name: `<tspan style="font-weight:600;font-size:20px">${sets[i]}</tspan><br/>${sizes[i]} people`,
    dataLabels: {
      align: onRight ? "right" : "left",
      verticalAlign: atBottom ? "bottom" : "top",
      style: { color: t.ink, fontSize: "16px", fontWeight: "400", textOutline: "none" },
    },
  };
});
const countLabels = Array.from({ length: (1 << n) - 1 }, (_, k) => k + 1).map((mask) => {
  const spot = regionSpot(mask);
  return {
    x: spot.x,
    y: spot.y,
    name: String(exclusive(mask)),
    dataLabels: { style: { color: t.ink, fontSize: "20px", fontWeight: "600", textOutline: "none" } },
  };
});

// Hover cells: a fine grid of invisible markers, each named after the region it lies in
const cell = 6;
const hoverCells = [];
for (let x = cell / 2; x < plotW; x += cell) {
  for (let y = cell / 2; y < plotH; y += cell) {
    const mask = centers.reduce((m, c, i) => (Math.hypot(x - c.x, y - c.y) <= radii[i] ? m | (1 << i) : m), 0);
    if (mask) hoverCells.push({ x, y, name: `${regionName(mask)}: ${exclusive(mask)} people` });
  }
}

const total = Array.from({ length: (1 << n) - 1 }, (_, k) => exclusive(k + 1)).reduce((a, b) => a + b, 0);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    margin: [margin.top, margin.right, margin.bottom, margin.left],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "venn-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `People who hike, cycle or swim, ${total} altogether`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  xAxis: { visible: false, min: 0, max: plotW, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: 0, max: plotH, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormat: "{point.name}",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "16px" },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series: [
    circleSeries("Fills", (i) => ({
      fillColor: Highcharts.color(t.palette[i]).setOpacity(0.35).get("rgba"),
      lineWidth: 0,
    })),
    circleSeries("Outlines", () => ({ fillColor: "rgba(0,0,0,0)", lineColor: t.ink, lineWidth: 1.5 })),
    {
      name: "Labels",
      type: "scatter",
      clip: false,
      enableMouseTracking: false,
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        format: "{point.name}",
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        inside: true,
        verticalAlign: "middle",
        align: "center",
        y: 0,
      },
      data: [...nameLabels, ...countLabels],
    },
    {
      name: "Regions",
      type: "scatter",
      clip: false,
      stickyTracking: false,
      marker: { symbol: "square", radius: cell / 2, fillColor: "rgba(0,0,0,0)", lineWidth: 0 },
      data: hoverCells,
    },
  ],
});
