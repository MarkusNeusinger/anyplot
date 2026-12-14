// anyplot.ai
// spiral-timeseries: Spiral Time Series Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OUTPUT = "Output (kWh)"; // role: value
const CYCLE = "Cycle period"; // role: cycle_period

// Data: daily rooftop solar-panel output over 3 years; replace with your own records
let seed = 42;
const nextRandom = () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
  return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
};
const data = Array.from({ length: 3 * 365 }, (_, i) => {
  const dayOfYear = i % 365;
  const seasonal = Math.cos((2 * Math.PI * (dayOfYear - 172)) / 365); // peaks ~Jun 21
  const output = 28 + 1.2 * Math.floor(i / 365) + 16 * seasonal + 3 * (nextRandom() * 2 - 1);
  return {
    [DATE]: new Date(Date.UTC(2022, 0, 1) + i * 86400000).toISOString().slice(0, 10),
    [OUTPUT]: Math.round(output * 100) / 100,
    [CYCLE]: "year",
  };
});

// Plot: reads only data and the constants above
const DAY_MS = 86400000;
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const periodDays = { year: 365, month: 30, week: 7 }[data[0][CYCLE]] ?? 365;
const startMs = new Date(data[0][DATE]).getTime();
const spiral = data
  .filter((d) => d[OUTPUT] != null)
  .map((d) => {
    const elapsed = (new Date(d[DATE]).getTime() - startMs) / DAY_MS / periodDays;
    return [elapsed, (elapsed % 1) * 360, d[OUTPUT]]; // radius grows continuously: Archimedean
  });
const cyclesCount = Math.ceil(Math.max(...spiral.map((p) => p[0])) + 1e-9);
const values = spiral.map((p) => p[2]);
// Color bar bounds sit on round values so its ticks read cleanly
const barMin = Math.floor(Math.min(...values) / 5) * 5;
const barMax = Math.ceil(Math.max(...values) / 5) * 5;

// Imprint sequential ramp for marks (lines on the page), as [position, hex] stops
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

// A polar line series ignores visualMap, so draw one short segment per pair of
// consecutive points and color each by its mean value on the ramp.
const spiralSegments = spiral.slice(1).map(([r2, a2, v2], i) => {
  const [r1, a1, v1] = spiral[i];
  return {
    type: "line",
    coordinateSystem: "polar",
    data: [
      [r1, a1],
      [r2, a2],
    ],
    showSymbol: false,
    silent: true,
    lineStyle: { width: 3.5, color: rampAt(t.seqMarks, ((v1 + v2) / 2 - barMin) / (barMax - barMin)) },
  };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "spiral-timeseries · javascript · echarts · anyplot.ai",
    subtext: "Daily rooftop solar-panel output (kWh) · each revolution = 1 year",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  polar: {
    center: ["50%", "56%"],
    radius: "70%",
  },
  angleAxis: {
    type: "value",
    min: 0,
    max: 360,
    interval: 30,
    startAngle: 90,
    clockwise: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (value) => monthNames[Math.round(value / 30) % 12],
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  radiusAxis: {
    type: "value",
    min: 0,
    max: cyclesCount,
    interval: 1,
    axisLabel: { show: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  grid: { right: 90, width: 24, top: "32%", bottom: "32%" },
  xAxis: { type: "category", data: [""], show: false },
  yAxis: {
    type: "value",
    min: barMin,
    max: barMax,
    interval: 5,
    position: "right",
    name: OUTPUT,
    nameLocation: "end",
    nameGap: 18,
    nameTextStyle: { color: t.ink, fontSize: 14, align: "right" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    ...spiralSegments,
    // Cycle-start labels sit just above the spiral where each revolution begins, clear of the line
    {
      type: "scatter",
      coordinateSystem: "polar",
      data: Array.from({ length: cyclesCount }, (_, k) => [k, 0]),
      symbolSize: 7,
      silent: true,
      z: 5,
      itemStyle: { color: t.ink },
      label: {
        show: true,
        position: "top",
        distance: 12,
        color: t.inkSoft,
        fontSize: 14,
        backgroundColor: t.pageBg,
        padding: [2, 4],
        formatter: (p) => `Year ${p.value[0] + 1}`,
      },
    },
    // Color bar: a gradient bar on a value axis, so round kWh ticks can be read off
    {
      type: "bar",
      data: [barMax],
      barWidth: 24,
      silent: true,
      itemStyle: {
        color: new echarts.graphic.LinearGradient(
          0, 1, 0, 0,
          even(t.seqMarks).filter((_, n) => n % 16 === 0 || n === 255).map((c, n, a) => ({ offset: n / (a.length - 1), color: c })),
        ),
      },
    },
  ],
});
