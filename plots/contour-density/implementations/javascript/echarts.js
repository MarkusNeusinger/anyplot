// anyplot.ai
// contour-density: Density Contour Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Constants
const LEVEL_FRACTIONS = [0.05, 0.12, 0.2, 0.4, 0.6, 0.8]; // contour levels as shares of peak density

// Columns: set these to your data's column names
const ARRIVAL = "Arrival Time (hour of day)"; // role: x
const DWELL = "Dwell Time (minutes)"; // role: y

// Data: coffee-shop visits, arrival vs. dwell time (fixed-seed LCG); replace with your own records
let seed = 42;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function gaussianPair() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const r = Math.sqrt(-2 * Math.log(u1));
  return [r * Math.cos(2 * Math.PI * u2), r * Math.sin(2 * Math.PI * u2)];
}
function cluster(n, cx, cy, sx, sy) {
  const rows = [];
  for (let i = 0; i < n; i++) {
    const [z0, z1] = gaussianPair();
    rows.push({ [ARRIVAL]: cx + z0 * sx, [DWELL]: cy + z1 * sy });
  }
  return rows;
}
// Two visit patterns: brief morning coffee runs, and long afternoon work sessions
const data = cluster(380, 8.1, 14, 0.9, 5.5).concat(cluster(270, 14.6, 55, 1.6, 12));

// Plot: reads only data and the constants above
const points = data
  .filter((d) => d[ARRIVAL] != null && d[DWELL] != null)
  .map((d) => [d[ARRIVAL], d[DWELL]]);

// Bivariate Gaussian KDE on a regular grid
const xs = points.map((p) => p[0]);
const ys = points.map((p) => p[1]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const padX = (xMax - xMin) * 0.12;
const padY = (yMax - yMin) * 0.12;
const gx0 = xMin - padX;
const gx1 = xMax + padX;
const gy0 = yMin - padY;
const gy1 = yMax + padY;

const GRID = 120;
// Per-axis bandwidth: 0.6 x Scott's rule (sd * n^(-1/6)) so the rings follow the cloud
const sdOf = (v) => {
  const m = v.reduce((a, b) => a + b, 0) / v.length;
  return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (v.length - 1));
};
const bwX = 0.6 * sdOf(xs) * Math.pow(points.length, -1 / 6);
const bwY = 0.6 * sdOf(ys) * Math.pow(points.length, -1 / 6);
const gridX = Array.from({ length: GRID }, (_, i) => gx0 + (i * (gx1 - gx0)) / (GRID - 1));
const gridY = Array.from({ length: GRID }, (_, j) => gy0 + (j * (gy1 - gy0)) / (GRID - 1));

const density = Array.from({ length: GRID }, () => new Array(GRID).fill(0));
for (const [px, py] of points) {
  for (let i = 0; i < GRID; i++) {
    const dx = (gridX[i] - px) / bwX;
    const gaussX = Math.exp(-0.5 * dx * dx);
    if (gaussX < 1e-6) continue;
    for (let j = 0; j < GRID; j++) {
      const dy = (gridY[j] - py) / bwY;
      density[i][j] += gaussX * Math.exp(-0.5 * dy * dy);
    }
  }
}
let maxDensity = 0;
for (let i = 0; i < GRID; i++) {
  for (let j = 0; j < GRID; j++) maxDensity = Math.max(maxDensity, density[i][j]);
}

// --- Marching-triangles contour extraction -----------------------------------
// Each grid cell is split into 2 triangles so saddle points resolve without
// the extra case table a full marching-squares implementation would need.
function edgeCrossing(pa, pb, level) {
  const frac = (level - pa.z) / (pb.z - pa.z);
  return [pa.x + frac * (pb.x - pa.x), pa.y + frac * (pb.y - pa.y)];
}
function triangleSegment(p1, p2, p3, level) {
  const crossings = [];
  for (const [pa, pb] of [
    [p1, p2],
    [p2, p3],
    [p3, p1],
  ]) {
    if ((pa.z - level) * (pb.z - level) < 0) crossings.push(edgeCrossing(pa, pb, level));
  }
  return crossings.length === 2 ? crossings : null;
}

const contourData = [];
for (const frac of LEVEL_FRACTIONS) {
  const level = frac * maxDensity;
  for (let i = 0; i < GRID - 1; i++) {
    for (let j = 0; j < GRID - 1; j++) {
      const p00 = { x: gridX[i], y: gridY[j], z: density[i][j] };
      const p10 = { x: gridX[i + 1], y: gridY[j], z: density[i + 1][j] };
      const p11 = { x: gridX[i + 1], y: gridY[j + 1], z: density[i + 1][j + 1] };
      const p01 = { x: gridX[i], y: gridY[j + 1], z: density[i][j + 1] };
      const seg1 = triangleSegment(p00, p10, p11, level);
      if (seg1) contourData.push({ coords: seg1, value: frac, lineStyle: { width: 1.5 + frac * 2 } });
      const seg2 = triangleSegment(p00, p11, p01, level);
      if (seg2) contourData.push({ coords: seg2, value: frac, lineStyle: { width: 1.5 + frac * 2 } });
    }
  }
}

// Imprint marks ramp (contour lines sit on the page), sampled at 256 even steps for visualMap
function rampAt(stops, v) {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
}
const seqRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "contour-density · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 110, right: 230, top: 110, bottom: 100, containLabel: true },
  xAxis: {
    type: "value",
    name: ARRIVAL,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    scale: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: DWELL,
    nameLocation: "middle",
    nameGap: 56,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    scale: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  tooltip: {
    trigger: "item",
    confine: true,
    formatter: (p) =>
      p.seriesType === "lines"
        ? `Density contour<br/>${Math.round(p.data.value * 100)}% of peak density`
        : `Visit<br/>${ARRIVAL}: ${p.value[0].toFixed(1)}<br/>${DWELL}: ${p.value[1].toFixed(0)}`,
  },
  visualMap: {
    type: "continuous",
    seriesIndex: 1,
    min: LEVEL_FRACTIONS[0],
    max: LEVEL_FRACTIONS[LEVEL_FRACTIONS.length - 1],
    inRange: { color: seqRamp },
    text: [
      `High density\n${Math.round(LEVEL_FRACTIONS[LEVEL_FRACTIONS.length - 1] * 100)}% of peak`,
      `${Math.round(LEVEL_FRACTIONS[0] * 100)}% of peak\nLow density`,
    ],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    itemWidth: 16,
    itemHeight: 200,
    right: 30,
    top: "middle",
    orient: "vertical",
    hoverLink: false,
    calculable: false,
  },
  series: [
    {
      // Raw visit records — muted context underlay beneath the contours
      type: "scatter",
      data: points,
      symbolSize: 5,
      itemStyle: { color: t.inkSoft, opacity: 0.35 },
      z: 1,
    },
    {
      // KDE contour lines, colored by density level via the visualMap above
      type: "lines",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 0,
      yAxisIndex: 0,
      polyline: false,
      data: contourData,
      lineStyle: { opacity: 1 },
      z: 2,
    },
  ],
});
