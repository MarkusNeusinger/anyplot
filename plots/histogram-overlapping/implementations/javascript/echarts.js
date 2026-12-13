// anyplot.ai
// histogram-overlapping: Overlapping Histograms
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Short helpers for the in-memory sample (the browser has no seeded RNG)
function lcg(seed) {
  let state = seed;
  return function next() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

function normalSamples(rand, mean, stdDev, count) {
  const samples = [];
  for (let i = 0; i < count; i += 2) {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    const mag = Math.sqrt(-2.0 * Math.log(u1));
    samples.push(mean + stdDev * mag * Math.cos(2 * Math.PI * u2));
    samples.push(mean + stdDev * mag * Math.sin(2 * Math.PI * u2));
  }
  return samples.slice(0, count);
}

// Columns: set these to your data's column names
const GROUP = "Group"; // role: group
const SCORE = "Exam Score"; // role: values

// Data: replace this block with your own records, one object per row
const clampScore = (value) => Math.min(100, Math.max(0, value));
const data = [
  ["Control group", lcg(42), 68, 11],
  ["Treatment group", lcg(1337), 76, 10],
].flatMap(([group, rand, mean, stdDev]) =>
  normalSamples(rand, mean, stdDev, 220).map((v) => ({ [GROUP]: group, [SCORE]: clampScore(v) })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))];
const scoresOf = (group) => data.filter((d) => d[GROUP] === group && d[SCORE] != null).map((d) => d[SCORE]);

// Shared bin edges across all groups
const allScores = data.filter((d) => d[SCORE] != null).map((d) => d[SCORE]);
const dataMin = Math.min(...allScores);
const dataMax = Math.max(...allScores);
const binCount = 20;
const binWidth = (dataMax - dataMin) / binCount;
const binIndexFor = (value) => Math.min(binCount - 1, Math.max(0, Math.floor((value - dataMin) / binWidth)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-overlapping · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 50,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 90, right: 60, top: 110, bottom: 80 },
  xAxis: {
    type: "value",
    name: SCORE,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
    scale: true,
  },
  yAxis: {
    type: "value",
    name: "Frequency",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: groups.map((group, i) => {
    const scores = scoresOf(group);
    const counts = new Array(binCount).fill(0);
    for (const value of scores) counts[binIndexFor(value)] += 1;
    const mean = scores.reduce((sum, v) => sum + v, 0) / scores.length;
    return {
      name: group,
      type: "custom",
      // one rectangle per bin, spanning its real [start, end] interval on the value axis
      renderItem: (params, api) => {
        const [x0, y0] = api.coord([api.value(0), api.value(2)]);
        const [x1, yBase] = api.coord([api.value(1), 0]);
        return {
          type: "rect",
          shape: { x: x0, y: y0, width: x1 - x0, height: yBase - y0 },
          style: api.style(),
        };
      },
      encode: { x: [0, 1], y: 2 },
      data: counts.map((count, b) => [dataMin + b * binWidth, dataMin + (b + 1) * binWidth, count]),
      itemStyle: {
        color: t.palette[i],
        opacity: 0.55,
        borderColor: t.pageBg,
        borderWidth: 1,
      },
      emphasis: { disabled: true },
      z: 2 + i,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.palette[i], type: "dashed", width: 2 },
        label: { show: true, formatter: `${String(group).split(" ")[0]} mean`, color: t.inkSoft, fontSize: 12 },
        data: [{ xAxis: mean }],
      },
    };
  }),
});
