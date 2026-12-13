// anyplot.ai
// drawdown-basic: Drawdown Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const PRICE = "NAV ($)"; // role: price

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG + Box-Muller for reproducible pseudo-normal daily returns.
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(20260111);
function gaussian() {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// Simulated NAV on ~3 years of weekdays: uptrend, bear-market decline, recovery leg.
const START = Date.UTC(2021, 0, 4);
const DAY_MS = 86400000;
let navValue = 100;
const data = Array.from({ length: 756 }, (_, i) => {
  if (i > 0) {
    let mu = 0.0012;
    let sigma = 0.01;
    if (i < 350) {
      mu = 0.0009;
      sigma = 0.0085;
    } else if (i < 500) {
      mu = -0.0022;
      sigma = 0.016;
    }
    navValue *= 1 + mu + sigma * gaussian();
  }
  const day = new Date(START + (Math.floor(i / 5) * 7 + (i % 5)) * DAY_MS);
  return { [DATE]: day.toISOString().slice(0, 10), [PRICE]: Number(navValue.toFixed(2)) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[PRICE] != null);
const times = rows.map((d) => new Date(d[DATE]).getTime());
const nav = rows.map((d) => d[PRICE]);

// Drawdown = decline from the running maximum NAV, as a percentage.
const runningMax = [];
let peak = -Infinity;
for (let i = 0; i < nav.length; i++) {
  peak = Math.max(peak, nav[i]);
  runningMax.push(peak);
}
const drawdown = nav.map((v, i) => ((v - runningMax[i]) / runningMax[i]) * 100);

let maxDdIdx = 0;
for (let i = 1; i < drawdown.length; i++) {
  if (drawdown[i] < drawdown[maxDdIdx]) maxDdIdx = i;
}
let peakIdx = maxDdIdx;
for (let i = maxDdIdx; i >= 0; i--) {
  if (drawdown[i] === 0) {
    peakIdx = i;
    break;
  }
}
let recoveryIdx = null;
for (let i = maxDdIdx + 1; i < drawdown.length; i++) {
  if (drawdown[i] >= -0.001) {
    recoveryIdx = i;
    break;
  }
}

const navSeriesData = times.map((tm, i) => [tm, nav[i]]);
const drawdownSeriesData = times.map((tm, i) => [tm, Number(drawdown[i].toFixed(2))]);

const maxDdPct = drawdown[maxDdIdx].toFixed(1);
const declineDays = maxDdIdx - peakIdx;
const statsText =
  recoveryIdx !== null
    ? `Max Drawdown: ${maxDdPct}% · Decline: ${declineDays}d · Recovery: ${recoveryIdx - maxDdIdx}d`
    : `Max Drawdown: ${maxDdPct}% · Decline: ${declineDays}d · Recovery: ongoing`;

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
const markPointData = [
  {
    name: "Max Drawdown",
    coord: [times[maxDdIdx], drawdown[maxDdIdx]],
    symbol: "pin",
    symbolSize: 68,
    itemStyle: { color: t.palette[4] },
    label: { color: "#FFFFFF", fontSize: 13, fontWeight: 600, formatter: () => `${maxDdPct}%` },
  },
];
if (recoveryIdx !== null) {
  markPointData.push({
    name: "Recovery",
    coord: [times[recoveryIdx], drawdown[recoveryIdx]],
    symbol: "circle",
    symbolSize: 14,
    itemStyle: { color: t.ink },
    label: { show: true, position: "top", distance: 10, color: t.ink, fontSize: 13, formatter: "Recovery" },
  });
}

chart.setOption({
  useUTC: true,
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Tech Growth Fund · drawdown-basic · javascript · echarts · anyplot.ai",
    subtext: statsText,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 21, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: ["Portfolio NAV", "Drawdown"],
    top: 108,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 22,
    itemHeight: 12,
  },
  grid: { left: 110, right: 110, top: 172, bottom: 90 },
  xAxis: {
    type: "time",
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: [
    {
      type: "value",
      name: "Drawdown (%)",
      nameTextStyle: { color: t.inkSoft, fontSize: 14 },
      max: 0,
      position: "left",
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      type: "value",
      name: PRICE,
      nameTextStyle: { color: t.inkSoft, fontSize: 14 },
      position: "right",
      scale: true,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
  ],
  series: [
    {
      name: "Portfolio NAV",
      type: "line",
      yAxisIndex: 1,
      data: navSeriesData,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 2.5 },
      itemStyle: { color: t.palette[0] },
    },
    {
      name: "Drawdown",
      type: "line",
      yAxisIndex: 0,
      data: drawdownSeriesData,
      symbol: "none",
      lineStyle: { color: t.palette[4], width: 2 },
      itemStyle: { color: t.palette[4] },
      areaStyle: { color: t.palette[4], opacity: 0.32 },
      markPoint: { data: markPointData },
    },
  ],
});
