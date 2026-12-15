// anyplot.ai
// venn-basic: Venn Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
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

// Plot box inside the chart, in CSS px; data coordinates are px from its top-left
const margin = { top: 70, right: 20, bottom: 20, left: 20 };
const plotW = mount.width - margin.left - margin.right;
const plotH = mount.height - margin.top - margin.bottom;
const cx = plotW / 2;
const cy = plotH / 2;

// Radius ~ sqrt(set size): circle area stays proportional to set size
const sizes = sets.map((_, i) => inclusive(1 << i));
const scale = (plotW * 0.247) / Math.sqrt(Math.max(...sizes));
const radii = sizes.map((s) => Math.sqrt(s) * scale);
const avgR = radii.reduce((a, b) => a + b, 0) / n;

// Centers: a pair side by side, three sets at the corners of an upward triangle
const spread = avgR * 0.62;
const centers =
  n === 2
    ? [
        { x: cx - (radii[0] + radii[1]) * 0.375, y: cy },
        { x: cx + (radii[0] + radii[1]) * 0.375, y: cy },
      ]
    : [
        { x: cx - spread, y: cy - spread * 0.58 },
        { x: cx + spread, y: cy - spread * 0.58 },
        { x: cx, y: cy + spread * 0.78 },
      ].slice(0, n);

// Label spot of a region: the grid point deepest inside it (farthest from every circle edge)
const regionSpot = (mask) => {
  let best = { x: cx, y: cy, depth: -Infinity };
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

const circleSeries = {
  name: "Sets",
  type: "scatter",
  clip: false,
  enableMouseTracking: false,
  data: centers.map((c, i) => ({
    x: c.x,
    y: c.y,
    marker: {
      symbol: "circle",
      radius: radii[i],
      fillColor: Highcharts.color(t.palette[i]).setOpacity(0.55).get("rgba"),
      lineColor: t.palette[i],
      lineWidth: 2,
    },
  })),
};

// Set names sit just outside their circles; region counts sit inside their regions
const nameLabels = centers.map((c, i) => ({
  x: c.x,
  y: i === 2 ? c.y + radii[i] + 24 : c.y - radii[i] - 18,
  name: sets[i],
  dataLabels: { style: { color: t.ink, fontSize: "18px", fontWeight: "600", textOutline: "none" } },
}));
const countLabels = Array.from({ length: (1 << n) - 1 }, (_, k) => k + 1).map((mask) => {
  const spot = regionSpot(mask);
  return {
    x: spot.x,
    y: spot.y,
    name: String(exclusive(mask)),
    dataLabels: { style: { color: t.ink, fontSize: "20px", fontWeight: "600", textOutline: "none" } },
  };
});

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
  xAxis: { visible: false, min: 0, max: plotW, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: 0, max: plotH, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
  },
  series: [
    circleSeries,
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
  ],
});
