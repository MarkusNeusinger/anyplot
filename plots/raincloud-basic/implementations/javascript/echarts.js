// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Deterministic generator, also used for the rain jitter below
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);

// Columns: set these to your data's column names
const ZONE = "Reef zone"; // role: category
const LENGTH = "Parrotfish length (cm)"; // role: value

// Data: replace this block with your own records, one object per row
// Invented body lengths of 450 parrotfish in four reef zones. "Lagoon" is a
// mixture of young and grown fish that a plain box plot would hide.
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
// Redraw until the length falls inside the zone's range, rounded to 0.1 cm
const drawIn = (lo, hi, draw) => {
  let v = draw();
  while (v < lo || v > hi) v = draw();
  return Math.round(v * 10) / 10;
};
const groups = [
  { name: "Lagoon", n: 180, draw: () => drawIn(5, 34, () => (rand() < 0.5 ? randNormal(10, 1.6) : randNormal(26, 3))) },
  { name: "Seagrass bed", n: 120, draw: () => drawIn(7, 22, () => 7 - 3.4 * Math.log(Math.max(rand(), 1e-9))) },
  { name: "Reef crest", n: 60, draw: () => drawIn(22, 32, () => randNormal(27, 2.4)) },
  { name: "Outer slope", n: 90, draw: () => drawIn(24, 42, () => randNormal(32, 4.2)) },
];
const data = groups.flatMap((g) =>
  Array.from({ length: g.n }, () => ({ [ZONE]: g.name, [LENGTH]: g.draw() }))
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[ZONE]))];
const rawData = categories.map((c) => data.filter((d) => d[ZONE] === c).map((d) => d[LENGTH]));

// --- Statistics helpers -------------------------------------------------
function quantile(sorted, p) {
  const idx = p * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

function stdDev(arr) {
  const mean = arr.reduce((a, b) => a + b, 0) / arr.length;
  const variance = arr.reduce((a, b) => a + (b - mean) ** 2, 0) / (arr.length - 1);
  return Math.sqrt(variance);
}

const GRID_SIZE = 80;
const CLOUD_HEIGHT = 0.45;
const BOX_HALF_HEIGHT = 0.07;
const RAIN_CENTER_OFFSET = 0.3;
const RAIN_JITTER_HALF_WIDTH = 0.08;

const boxStats = [];
const violinData = [];
const rainPoints = [];
let globalMin = Infinity;
let globalMax = -Infinity;

rawData.forEach((data, i) => {
  const sorted = [...data].sort((a, b) => a - b);
  const q1 = quantile(sorted, 0.25);
  const median = quantile(sorted, 0.5);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  // Whiskers end at the outermost observations within 1.5 box lengths
  const whiskerLow = sorted.find((v) => v >= q1 - 1.5 * iqr);
  const whiskerHigh = [...sorted].reverse().find((v) => v <= q3 + 1.5 * iqr);
  boxStats.push({ whiskerLow, q1, median, q3, whiskerHigh });

  const bw = 0.9 * Math.min(stdDev(data), iqr / 1.34) * Math.pow(data.length, -0.2);
  // The cloud ends at the lowest and the highest observation
  const gridMin = sorted[0];
  const gridMax = sorted[sorted.length - 1];
  const grid = Array.from(
    { length: GRID_SIZE },
    (_, k) => gridMin + ((gridMax - gridMin) * k) / (GRID_SIZE - 1)
  );
  const density = grid.map((gx) => {
    let sum = 0;
    for (const xi of data) {
      const u = (gx - xi) / bw;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum / (data.length * bw * Math.sqrt(2 * Math.PI));
  });
  const maxDensity = Math.max(...density);
  violinData.push(grid.map((gx, k) => [gx, density[k] / maxDensity]));

  const jittered = data.map((value) => [
    value,
    i - RAIN_CENTER_OFFSET + (rand() * 2 - 1) * RAIN_JITTER_HALF_WIDTH,
  ]);
  rainPoints.push(jittered);

  globalMin = Math.min(globalMin, gridMin);
  globalMax = Math.max(globalMax, gridMax);
});

// Bounds on multiples of the 5 cm gridline step
const X_STEP = 5;
const xMin = Math.floor(globalMin / X_STEP) * X_STEP;
const xMax = Math.ceil(globalMax / X_STEP) * X_STEP;
// Integer bounds so the yAxis interval:1 ticks land exactly on category rows.
const yMin = -1;
const yMax = categories.length;

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Series builders ------------------------------------------------------
const cloudSeries = {
  name: "cloud",
  type: "custom",
  coordinateSystem: "cartesian2d",
  data: categories.map((_, i) => i),
  renderItem: (params, api) => {
    const i = params.dataIndex;
    const base = i + BOX_HALF_HEIGHT;
    const topPoints = violinData[i].map(([gx, d]) => api.coord([gx, base + d * CLOUD_HEIGHT]));
    const basePoints = violinData[i].map(([gx]) => api.coord([gx, base])).reverse();
    const color = t.palette[i % t.palette.length];
    return {
      type: "polygon",
      shape: { points: topPoints.concat(basePoints) },
      style: { fill: color, opacity: 0.5, stroke: color, lineWidth: 1.5 },
    };
  },
  z: 2,
};

const boxSeries = {
  name: "box",
  type: "custom",
  coordinateSystem: "cartesian2d",
  data: categories.map((_, i) => i),
  renderItem: (params, api) => {
    const i = params.dataIndex;
    const s = boxStats[i];
    const color = t.palette[i % t.palette.length];
    const top = i + BOX_HALF_HEIGHT;
    const bottom = i - BOX_HALF_HEIGHT;
    const q1Top = api.coord([s.q1, top]);
    const q3Bottom = api.coord([s.q3, bottom]);
    const whiskerLowStart = api.coord([s.whiskerLow, i]);
    const whiskerLowEnd = api.coord([s.q1, i]);
    const whiskerHighStart = api.coord([s.q3, i]);
    const whiskerHighEnd = api.coord([s.whiskerHigh, i]);
    const capLowTop = api.coord([s.whiskerLow, i + BOX_HALF_HEIGHT * 0.5]);
    const capLowBottom = api.coord([s.whiskerLow, i - BOX_HALF_HEIGHT * 0.5]);
    const capHighTop = api.coord([s.whiskerHigh, i + BOX_HALF_HEIGHT * 0.5]);
    const capHighBottom = api.coord([s.whiskerHigh, i - BOX_HALF_HEIGHT * 0.5]);
    const medianTop = api.coord([s.median, top]);
    const medianBottom = api.coord([s.median, bottom]);
    const line = (p1, p2) => ({
      type: "line",
      shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
      style: { stroke: color, lineWidth: 2 },
    });
    return {
      type: "group",
      children: [
        line(whiskerLowStart, whiskerLowEnd),
        line(whiskerHighStart, whiskerHighEnd),
        line(capLowTop, capLowBottom),
        line(capHighTop, capHighBottom),
        {
          type: "rect",
          shape: {
            x: q1Top[0],
            y: q1Top[1],
            width: q3Bottom[0] - q1Top[0],
            height: q3Bottom[1] - q1Top[1],
          },
          style: { fill: color, opacity: 0.85, stroke: t.ink, lineWidth: 1.5 },
        },
        {
          type: "line",
          shape: { x1: medianTop[0], y1: medianTop[1], x2: medianBottom[0], y2: medianBottom[1] },
          style: { stroke: t.pageBg, lineWidth: 2.5 },
        },
      ],
    };
  },
  z: 3,
};

const rainSeries = categories.map((_, i) => ({
  name: `rain-${i}`,
  type: "scatter",
  data: rainPoints[i],
  symbolSize: 9,
  itemStyle: { color: t.palette[i % t.palette.length], opacity: 0.6 },
  z: 4,
}));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "raincloud-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 70, right: 60, top: 100, bottom: 80, containLabel: true },
  xAxis: {
    type: "value",
    name: LENGTH,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    min: xMin,
    max: xMax,
    interval: X_STEP,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: ZONE,
    nameLocation: "middle",
    nameGap: 125,
    nameTextStyle: { color: t.ink, fontSize: 15 },
    min: yMin,
    max: yMax,
    interval: 1,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 15,
      formatter: (val) =>
        Math.abs(val - Math.round(val)) < 1e-6 && categories[Math.round(val)]
          ? categories[Math.round(val)]
          : "",
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [cloudSeries, boxSeries, ...rainSeries],
});
