// anyplot.ai
// line-markers: Line Plot with Markers
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONCENTRATION = "Substrate Concentration (mM)"; // role: x
const RATES = ["Wild-type", "Mutant"]; // role: y
const WILD_VMAX = "Wild-type Vmax"; // role: extra
const MUTANT_VMAX = "Mutant Vmax"; // role: extra
const RATE_AXIS = "Reaction Rate (µM/min)"; // role: extra

// Data: replace this block with your own records, one object per row
// Michaelis-Menten enzyme kinetics: v = Vmax * [S] / (Km + [S]), plus a small
// deterministic measurement jitter (fixed-seed LCG, no Math.random in browser).
const data = (() => {
  let seed = 42;
  const lcgNoise = (scale) => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return (seed / 0x7fffffff - 0.5) * 2 * scale;
  };
  const substrate = [0.5, 1, 2, 3, 5, 8, 12, 18, 25, 35, 45];
  const params = [
    { vmax: 98, km: 4.5, col: WILD_VMAX },
    { vmax: 65, km: 14, col: MUTANT_VMAX },
  ];
  const rows = substrate.map((s) => ({ [CONCENTRATION]: s }));
  params.forEach(({ vmax, km, col }, i) =>
    rows.forEach((row) => {
      row[RATES[i]] = Math.round(((vmax * row[CONCENTRATION]) / (km + row[CONCENTRATION]) + lcgNoise(2.2)) * 10) / 10;
      row[col] = vmax;
    }),
  );
  return rows;
})();

// Plot: reads only data and the constants above
const VMAXES = [WILD_VMAX, MUTANT_VMAX];
const shapes = ["circle", "diamond", "triangle", "rect", "roundRect", "pin", "arrow", "none"];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Enzyme Kinetics · line-markers · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: RATES,
    top: 76,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 24,
    itemHeight: 14,
  },
  grid: { left: 100, right: 70, top: 150, bottom: 100 },
  xAxis: {
    type: "value",
    name: CONCENTRATION,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: RATE_AXIS,
    nameLocation: "middle",
    nameGap: 64,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: RATES.map((variant, i) => ({
    name: variant,
    type: "line",
    data: data.map((d) => [d[CONCENTRATION], d[variant]]),
    symbol: shapes[i],
    symbolSize: 16 + 2 * i,
    lineStyle: { width: 3.5, color: t.palette[i] },
    itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
    markLine: {
      symbol: "none",
      silent: true,
      label: { formatter: VMAXES[i], color: t.palette[i], fontSize: 13, position: "insideEndTop" },
      lineStyle: { type: "dashed", color: t.palette[i] + "99", width: 1.5 },
      data: [{ yAxis: data[0][VMAXES[i]] }],
    },
  })),
});
