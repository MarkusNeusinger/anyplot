// anyplot.ai
// swarm-basic: Basic Swarm Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Treatment group"; // role: category
const CRP = "CRP (mg/L)"; // role: value

// Data: CRP (C-reactive protein) levels across a dose-escalation trial,
// one record per patient; replace this block with your own records
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rng = lcg(42);
function randNormal() {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const trial = [
  { name: "Placebo", n: 45, mean: 3.2, sd: 0.9 },
  { name: "Low Dose", n: 45, mean: 2.6, sd: 0.8 },
  { name: "Medium Dose", n: 45, mean: 1.9, sd: 0.7 },
  { name: "High Dose", n: 45, mean: 1.3, sd: 0.6 },
];
const data = trial.flatMap((g) =>
  Array.from({ length: g.n }, () => ({
    [GROUP]: g.name,
    [CRP]: Math.max(0.1, g.mean + randNormal() * g.sd),
  })),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[GROUP]))];
const groupValues = categories.map((c) => data.filter((d) => d[GROUP] === c).map((d) => d[CRP]));
const groupMeans = groupValues.map((v) => v.reduce((a, b) => a + b, 0) / v.length);

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// Fix both axis extents up front so the coordinate system is fully
// deterministic before any point is placed.
const allValues = groupValues.flat();
const yPad = (Math.max(...allValues) - Math.min(...allValues)) * 0.08;
const yMin = Math.max(0, Math.floor(Math.min(...allValues) - yPad));
const yMax = Math.ceil(Math.max(...allValues) + yPad);
const xPad = 0.5; // half a category on each side; ticks every 0.5 land on the integer category positions

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "swarm-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [{ name: "Group mean", icon: "diamond" }],
    right: 60,
    top: 56,
    itemWidth: 12,
    itemHeight: 12,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: 100, right: 60, top: 100, bottom: 80 },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${categories[Math.round(p.value[0])] ?? p.seriesName}<br/>${CRP}: ${p.value[1].toFixed(2)}`,
  },
  xAxis: {
    type: "value",
    min: -xPad,
    max: categories.length - 1 + xPad,
    interval: 0.5,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (Number.isInteger(v) ? categories[v] ?? "" : ""),
      showMaxLabel: false,
    },
    axisLine: { lineStyle: { color: t.inkSoft }, onZero: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    name: CRP,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft }, onZero: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
});

// --- Beeswarm layout ---------------------------------------------------------
// ECharts has no native swarm/beeswarm series. Rather than bucketing points
// into fixed-width bins (which produces a blocky, grid-like silhouette), this
// greedily places each point at the nearest collision-free slot using the
// chart's own pixel projection (`convertToPixel`/`convertFromPixel`) — the
// same technique ECharts' own beeswarm/packed-scatter examples use — so the
// swarm reads as a continuous organic shape at any density.
const SYMBOL_SIZE = 14;
const GAP = SYMBOL_SIZE * 0.92; // slight overlap reads as a continuous swarm
function beeswarmLayout(ci, values) {
  const basePx = values.map((v) => chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [ci, v]));
  const order = basePx.map((_, i) => i).sort((a, b) => basePx[a][1] - basePx[b][1]);
  const placed = [];
  const finalX = new Array(values.length);
  order.forEach((i) => {
    const [cx, cy] = basePx[i];
    let px = cx;
    let k = 0;
    while (k < 200 && placed.some((p) => Math.hypot(p.x - px, p.y - cy) < GAP)) {
      k += 1;
      const step = Math.ceil(k / 2);
      const side = k % 2 === 1 ? 1 : -1;
      px = cx + side * step * GAP;
    }
    placed.push({ x: px, y: cy });
    finalX[i] = chart.convertFromPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [px, cy])[0];
  });
  return finalX;
}

const pointSeries = categories.map((name, ci) => {
  const values = groupValues[ci];
  const xs = beeswarmLayout(ci, values);
  return {
    name,
    type: "scatter",
    data: values.map((v, i) => [xs[i], v]),
    symbolSize: SYMBOL_SIZE,
    itemStyle: { color: t.palette[ci], opacity: 0.8 },
  };
});

const meanSeries = {
  name: "Group mean",
  type: "scatter",
  data: groupMeans.map((m, ci) => [ci, m]),
  symbol: "diamond",
  symbolSize: 24,
  itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
  z: 3,
};

chart.setOption({ series: [...pointSeries, meanSeries] });
