// anyplot.ai
// curve-power-duration: Mean-Maximal Power Duration Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const REFERENCE_DURATIONS = [5, 60, 300, 1200]; // sprint, 1 min, 5 min, 20 min (FTP proxy)
const TICK_DURATIONS = [1, 5, 30, 60, 300, 1200, 3600, 18000];

// Columns: set these to your data's column names
const DURATION = "Duration (s)"; // role: duration_s
const POWER = "Mean-maximal power (W)"; // role: power_w
const MODEL_POWER = "Critical power model (W)"; // role: model_power_w

// Data: replace this block with your own records, one object per row
// Synthetic well-trained cyclist: CP = 280 W, W' = 20 000 J, sprint peak near 1 100 W
const data = (() => {
  const cp = 280;
  const wPrime = 20000;
  const sprintPeak = 1100;
  const n = 45;
  // Fixed boosts (fraction above the model) so the curve is reproducible
  const boostPct = [
    0.21, 0.20, 0.19, 0.18, 0.17, 0.17, 0.16, 0.15, 0.14, 0.14,
    0.13, 0.12, 0.11, 0.11, 0.10, 0.09, 0.09, 0.08, 0.07, 0.07,
    0.06, 0.06, 0.05, 0.05, 0.04, 0.04, 0.04, 0.03, 0.03, 0.03,
    0.02, 0.02, 0.02, 0.02, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01,
    0.01, 0.01, 0.01, 0.01, 0.01,
  ];
  let lastP = Infinity;
  return Array.from({ length: n }, (_, i) => {
    const d = Math.exp((Math.log(18000) / (n - 1)) * i);
    const model = cp + wPrime / d;
    // Short efforts are limited by neuromuscular power, not by the hyperbolic model
    const sprintLimit = d < 200 ? sprintPeak * Math.pow(d, -0.18) : Infinity;
    const p = Math.min(Math.round(Math.min(model * (1 + boostPct[i]), sprintLimit)), lastP);
    lastP = p;
    return { [DURATION]: d, [POWER]: p, [MODEL_POWER]: model };
  });
})();

// Plot: reads only data and the constants above
// Critical power is the model's long-duration asymptote: P = CP + W'/t is linear in 1/t
const first = data[0];
const last = data[data.length - 1];
const wPrime = (first[MODEL_POWER] - last[MODEL_POWER]) / (1 / first[DURATION] - 1 / last[DURATION]);
const cp = last[MODEL_POWER] - wPrime / last[DURATION];

// The hyperbolic model is not valid for sprints: draw it where it stays on the power scale
const POWER_STEP = 200;
const powerTop = Math.ceil(Math.max(...data.map((d) => d[POWER])) / POWER_STEP) * POWER_STEP;
const powerBottom = Math.floor(Math.min(cp, ...data.map((d) => d[POWER])) / POWER_STEP) * POWER_STEP;
const modelData = data
  .filter((d) => d[MODEL_POWER] <= powerTop)
  .map((d) => [d[DURATION], d[MODEL_POWER]]);

const formatDuration = (s) => {
  const v = Math.round(s);
  if (v < 60) return v + " s";
  if (v < 3600) return Math.round(v / 60) + " min";
  return (v / 3600).toFixed(1).replace(".0", "") + " h";
};

const durationMin = Math.min(...data.map((d) => d[DURATION]));
const durationMax = Math.max(...data.map((d) => d[DURATION]));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "curve-power-duration · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  legend: {
    top: 110,
    right: 130,
    orient: "vertical",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 16,
    backgroundColor: t.elevatedBg,
    borderRadius: 4,
    padding: [10, 14],
  },

  grid: { left: 110, right: 90, top: 90, bottom: 80 },

  xAxis: {
    type: "log",
    min: durationMin,
    max: durationMax,
    name: "Effort duration",
    nameLocation: "middle",
    nameGap: 54,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: TICK_DURATIONS,
      formatter: (val) => formatDuration(val),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { customValues: TICK_DURATIONS, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  yAxis: {
    type: "value",
    min: powerBottom,
    max: powerTop,
    interval: POWER_STEP,
    name: POWER,
    nameLocation: "middle",
    nameGap: 76,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value} W" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    {
      name: "Mean-maximal power",
      type: "line",
      data: data.map((d) => [d[DURATION], d[POWER]]),
      smooth: 0.3,
      showSymbol: false,
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        label: {
          position: "insideEndTop",
          color: t.ink,
          fontSize: 16,
          formatter: (p) => formatDuration(p.data.xAxis),
          padding: [4, 6],
        },
        lineStyle: { type: "dashed", color: t.inkSoft, opacity: 0.55, width: 1.5 },
        data: REFERENCE_DURATIONS.map((s) => ({ xAxis: s })),
      },
    },
    {
      name: "Critical power model",
      type: "line",
      data: modelData,
      smooth: false,
      showSymbol: false,
      lineStyle: { width: 2.5, type: "dashed", color: t.palette[1] },
      itemStyle: { color: t.palette[1] },
    },
    {
      name: `CP asymptote (${Math.round(cp)} W)`,
      type: "line",
      data: [[durationMin, cp], [durationMax, cp]],
      showSymbol: false,
      lineStyle: { width: 3, type: "dotted", color: t.palette[4] },
      itemStyle: { color: t.palette[4] },
    },
  ],
});
