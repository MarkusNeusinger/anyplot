// anyplot.ai
// voronoi-basic: Voronoi Diagram for Spatial Partitioning
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "X coordinate (km)"; // role: x
const Y = "Y coordinate (km)"; // role: y

// Data: replace this block with your own records, one object per row
// (retail store locations across a service region, in km)
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const data = Array.from({ length: 14 }, () => ({
  [X]: 6 + rand() * 88,
  [Y]: 6 + rand() * 88,
}));

// Plot: reads only data and the constants above
// Bounding box: a square from 0 to the next multiple of 10 above the largest coordinate
const DOMAIN = Math.ceil(Math.max(...data.flatMap((d) => [d[X], d[Y]])) / 10) * 10;

// Clip a polygon to the half-plane a*x + b*y <= c
function clipPolygon(poly, a, b, c) {
  const eps = 1e-9;
  const out = [];
  for (let i = 0; i < poly.length; i++) {
    const cur = poly[i];
    const nxt = poly[(i + 1) % poly.length];
    const fCur = a * cur[0] + b * cur[1] - c;
    const fNxt = a * nxt[0] + b * nxt[1] - c;
    const curIn = fCur <= eps;
    const nxtIn = fNxt <= eps;
    if (curIn) out.push(cur);
    if (curIn !== nxtIn) {
      const tt = fCur / (fCur - fNxt);
      out.push([cur[0] + tt * (nxt[0] - cur[0]), cur[1] + tt * (nxt[1] - cur[1])]);
    }
  }
  return out;
}

// Voronoi cells: clip the bounding box against each pairwise bisector
const BOUNDS = [
  [0, 0],
  [DOMAIN, 0],
  [DOMAIN, DOMAIN],
  [0, DOMAIN],
];
const cells = data.map((p, i) => {
  let poly = BOUNDS;
  data.forEach((q, j) => {
    if (i === j) return;
    const a = q[X] - p[X];
    const b = q[Y] - p[Y];
    const c = (q[X] * q[X] + q[Y] * q[Y] - p[X] * p[X] - p[Y] * p[Y]) / 2;
    poly = clipPolygon(poly, a, b, c);
  });
  return poly;
});

// Greedy coloring: cells that share an edge (two common vertices) never share a fill
const sharesEdge = (u, v) =>
  u.filter((pu) => v.some((pv) => Math.hypot(pu[0] - pv[0], pu[1] - pv[1]) < 1e-6)).length >= 2;
const fillIndex = [];
cells.forEach((cell, i) => {
  const taken = new Set(cells.slice(0, i).flatMap((other, j) => (sharesEdge(cell, other) ? [fillIndex[j]] : [])));
  let k = 0;
  while (taken.has(k)) k++;
  fillIndex.push(k % t.palette.length);
});

const chart = echarts.init(document.getElementById("container"));

// Title (fontsize scaled to the descriptive-prefix length)
const title = "Retail Store Service Areas · voronoi-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 36,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  grid: { left: 150, right: 150, top: 180, bottom: 120 },
  xAxis: {
    type: "value",
    min: 0,
    max: DOMAIN,
    name: X,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: DOMAIN,
    name: Y,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 1,
      renderItem: (params, api) => {
        const cell = cells[params.dataIndex];
        const points = cell.map((pt) => api.coord(pt));
        return {
          type: "polygon",
          shape: { points },
          style: {
            fill: t.palette[fillIndex[params.dataIndex]],
            opacity: 0.62,
            stroke: t.pageBg,
            lineWidth: 3,
          },
        };
      },
      data: data.map((d) => [d[X], d[Y]]),
      encode: { x: 0, y: 1 },
    },
    {
      type: "scatter",
      data: data.map((d) => [d[X], d[Y]]),
      symbolSize: 18,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2.5 },
      z: 3,
      silent: true,
    },
  ],
});
