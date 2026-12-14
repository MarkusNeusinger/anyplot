// anyplot.ai
// strip-basic: Basic Strip Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Seeded generators (no seeded RNG in the browser)
function makeRng(seed) {
  let state = seed;
  return function next() {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}

function gaussian(rng) {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const METHOD = "Teaching method"; // role: category
const SCORE = "Exam Score (%)"; // role: value

// Data: replace this block with your own records, one object per row
const rng = makeRng(42);
const groups = [
  { name: "Lecture-Based", mean: 72, std: 9, n: 70 },
  { name: "Flipped Classroom", mean: 78, std: 7, n: 70 },
  { name: "Project-Based", mean: 81, std: 11, n: 70 },
  { name: "Blended", mean: 76, std: 8, n: 70 },
];
const data = groups.flatMap((g) =>
  Array.from({ length: g.n }, () => ({
    [METHOD]: g.name,
    [SCORE]: Math.round(Math.min(100, Math.max(0, g.mean + gaussian(rng) * g.std)) * 10) / 10,
  })),
);

// Plot: reads only data and the constants above
const methods = [...new Set(data.map((d) => d[METHOD]))];
const scores = data.map((d) => d[SCORE]).filter((v) => v != null);

// Jitter is layout, not data: a pixel offset from the category tick, so the
// category coordinate of every point stays exact.
const jitterRng = makeRng(7);
const JITTER_PX = 90;

const meanOf = (rows) => rows.reduce((sum, d) => sum + d[SCORE], 0) / rows.length;
const categoryMeans = [];

const series = methods.map((method, i) => {
  const rows = data.filter((d) => d[METHOD] === method && d[SCORE] != null);
  categoryMeans.push([method, meanOf(rows)]);
  return {
    name: method,
    type: "scatter",
    data: rows.map((d) => ({
      value: [method, d[SCORE]],
      symbolOffset: [(jitterRng() - 0.5) * 2 * JITTER_PX, 0],
    })),
    symbolSize: 12,
    itemStyle: { color: t.palette[i % t.palette.length], opacity: 0.6, borderColor: t.pageBg, borderWidth: 1 },
  };
});

// Group-mean reference line (spec Notes). A category axis snaps any fractional
// coordinate to an integer index, so a markLine cannot be confined to one
// band; a `custom` series draws it with the same pixel-space offset as the jitter.
const meanLineSeries = {
  name: "Group Mean",
  type: "custom",
  silent: true,
  z: 5,
  data: categoryMeans,
  encode: { x: 0, y: 1 },
  itemStyle: { color: t.inkSoft },
  renderItem: (params, api) => {
    const point = api.coord([api.value(0), api.value(1)]);
    return {
      type: "line",
      shape: { x1: point[0] - JITTER_PX, y1: point[1], x2: point[0] + JITTER_PX, y2: point[1] },
      style: { stroke: t.inkSoft, lineWidth: 2, lineDash: [6, 4] },
    };
  },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "strip-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Group Mean"],
    top: 52,
    right: 60,
    icon: "path://M0,4 h5 v2 h-5 z M8,4 h5 v2 h-5 z M16,4 h5 v2 h-5 z",
    itemWidth: 30,
    itemHeight: 10,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 100, right: 60, top: 100, bottom: 100 },
  xAxis: {
    type: "category",
    data: methods,
    name: METHOD,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SCORE,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor((Math.min(...scores) - 2) / 10) * 10,
    max: Math.min(100, Math.ceil((Math.max(...scores) + 2) / 10) * 10),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [...series, meanLineSeries],
});
