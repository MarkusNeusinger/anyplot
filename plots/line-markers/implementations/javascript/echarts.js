// anyplot.ai
// line-markers: Line Plot with Markers
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONC = "Substrate Concentration (mM)"; // role: x
const RATES = ["Wild-type", "Mutant"]; // role: y

// Data: Michaelis-Menten enzyme kinetics (wild-type vs mutant), one row per measurement
const data = [
  { [CONC]: 0.5, "Wild-type": 10.2, Mutant: 4.4 },
  { [CONC]: 1, "Wild-type": 17.9, Mutant: 5.3 },
  { [CONC]: 2, "Wild-type": 32, Mutant: 8.9 },
  { [CONC]: 3, "Wild-type": 40.1, Mutant: 10.9 },
  { [CONC]: 5, "Wild-type": 52.7, Mutant: 16 },
  { [CONC]: 8, "Wild-type": 63.6, Mutant: 21.9 },
  { [CONC]: 12, "Wild-type": 71.4, Mutant: 31.8 },
  { [CONC]: 18, "Wild-type": 76.9, Mutant: 38.1 },
  { [CONC]: 25, "Wild-type": 81.1, Mutant: 43.2 },
  { [CONC]: 35, "Wild-type": 85.6, Mutant: 46.2 },
  { [CONC]: 45, "Wild-type": 88.2, Mutant: 48.6 },
];

// Plot: reads only data and the constants above
const groups = RATES;
const Y_TITLE = "Reaction Rate (µM/min)";
const symbols = ["circle", "diamond", "rect", "triangle", "pin", "arrow", "roundRect", "emptyCircle"];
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
    data: groups,
    top: 76,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 24,
    itemHeight: 14,
  },
  grid: { left: 100, right: 70, top: 150, bottom: 100 },
  xAxis: {
    type: "value",
    name: CONC,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: Y_TITLE,
    nameLocation: "middle",
    nameGap: 64,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: groups.map((g, i) => ({
    name: g,
    type: "line",
    data: data.map((d) => [d[CONC], d[g]]),
    symbol: symbols[i % symbols.length],
    symbolSize: 16 + 2 * (i % 2),
    lineStyle: { width: 3.5, color: t.palette[i % t.palette.length] },
    itemStyle: { color: t.palette[i % t.palette.length], borderColor: t.pageBg, borderWidth: 2 },
    markLine: {
      symbol: "none",
      silent: true,
      label: {
        formatter: `${g} plateau`,
        color: t.palette[i % t.palette.length],
        opacity: 1,
        fontSize: 13,
        position: "insideEndTop",
      },
      lineStyle: { type: "dashed", color: t.palette[i % t.palette.length], opacity: 0.5, width: 1.5 },
      data: [{ type: "max" }],
    },
  })),
});
