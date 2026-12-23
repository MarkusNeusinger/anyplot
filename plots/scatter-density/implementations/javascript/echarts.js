// anyplot.ai
// scatter-density: Scatter Plot Colored by Point Density
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MEASURED = "Cuff-measured systolic BP (mmHg)"; // role: x
const ESTIMATED = "Wearable-estimated systolic BP (mmHg)"; // role: y

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return (seed + 0.5) / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  const rows = [];
  for (let i = 0; i < 3200; i++) {
    const fringe = rand() < 0.1;
    const cuff = fringe ? 132 + 22 * normal() : 124 + 11 * normal();
    const error = fringe ? 3 + 16 * normal() : 0.6 + 4.5 * normal();
    rows.push({ [MEASURED]: Math.round(cuff * 10) / 10, [ESTIMATED]: Math.round((cuff + error) * 10) / 10 });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[MEASURED]) && Number.isFinite(d[ESTIMATED]));
const xs = rows.map((d) => d[MEASURED]);
const ys = rows.map((d) => d[ESTIMATED]);
const n = rows.length;

// 2-D Gaussian KDE on standardized axes, Scott's bandwidth n^(-1/6)
const mean = (v) => v.reduce((a, b) => a + b, 0) / v.length;
const sd = (v) => Math.sqrt(v.reduce((a, b) => a + (b - mean(v)) ** 2, 0) / Math.max(1, v.length - 1)) || 1;
const [mx, my, sx, sy] = [mean(xs), mean(ys), sd(xs), sd(ys)];
const zx = xs.map((v) => (v - mx) / sx);
const zy = ys.map((v) => (v - my) / sy);
const h2 = n ** (-1 / 3);
const raw = zx.map((xi, i) => {
  let s = 0;
  for (let j = 0; j < n; j++) s += Math.exp(-((xi - zx[j]) ** 2 + (zy[i] - zy[j]) ** 2) / (2 * h2));
  return s;
});
const peak = Math.max(...raw);
// densest points last, so sparse points never cover the core
const points = rows
  .map((d, i) => [d[MEASURED], d[ESTIMATED], raw[i] / peak])
  .sort((a, b) => a[2] - b[2]);

// shared axis range for equal aspect, rounded to a 1-2-5 step of the span
const lo = Math.min(...xs, ...ys);
const hi = Math.max(...xs, ...ys);
const rough = (hi - lo) / 10;
const mag = 10 ** Math.floor(Math.log10(rough));
const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= rough);
const axisMin = Math.floor(lo / step) * step;
const axisMax = Math.ceil(hi / step) * step;

// Imprint sequential ramp for marks, sampled at even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

const axisStyle = (name, gap) => ({
  type: "value",
  name,
  nameLocation: "middle",
  nameGap: gap,
  nameTextStyle: { color: t.ink, fontSize: 18 },
  min: axisMin,
  max: axisMax,
  interval: step,
  axisLabel: { color: t.inkSoft, fontSize: 15 },
  axisLine: { show: true, lineStyle: { color: t.inkSoft } },
  axisTick: { lineStyle: { color: t.inkSoft } },
  splitLine: { lineStyle: { color: t.grid } },
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  textStyle: { color: t.inkSoft },
  title: [
    {
      text: "scatter-density · javascript · echarts · anyplot.ai",
      subtext: `${n.toLocaleString("en-US")} paired readings, each point colored by its 2-D kernel density`,
      left: "center",
      top: 22,
      textStyle: { color: t.ink, fontSize: 24, fontWeight: 500 },
      subtextStyle: { color: t.inkSoft, fontSize: 16 },
    },
    {
      text: "Point density\n(KDE, share\nof peak)",
      left: 1121,
      top: 236,
      textAlign: "center",
      textStyle: { color: t.ink, fontSize: 15, fontWeight: "normal", lineHeight: 20, align: "center" },
    },
  ],
  grid: { left: 110, right: 160, top: 110, bottom: 160 },
  xAxis: axisStyle(MEASURED, 44),
  yAxis: axisStyle(ESTIMATED, 62),
  visualMap: {
    type: "continuous",
    dimension: 2,
    min: 0,
    max: 1,
    calculable: false,
    orient: "vertical",
    right: 30,
    top: "middle",
    itemHeight: 520,
    itemWidth: 22,
    text: ["1.0 (peak)", "0"],
    textGap: 12,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    inRange: { color: even(t.seqMarks) },
  },
  series: [
    {
      type: "scatter",
      name: "Readings",
      data: points,
      symbolSize: 5,
      progressive: 0,
      itemStyle: { opacity: 1 },
      emphasis: { disabled: true },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, type: "dashed", width: 1.6 },
        label: { formatter: "1:1 line", position: "insideEndTop", color: t.ink, fontSize: 15 },
        data: [[{ coord: [axisMin, axisMin] }, { coord: [axisMax, axisMax] }]],
      },
    },
  ],
});
