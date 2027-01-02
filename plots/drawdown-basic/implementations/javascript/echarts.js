// anyplot.ai
// drawdown-basic: Drawdown Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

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
// Recovery = first day back at zero after a drawdown deeper than 5 %.
const recoveryIdxs = [];
let episodeMin = 0;
for (let i = 0; i < drawdown.length; i++) {
  if (drawdown[i] < 0) {
    episodeMin = Math.min(episodeMin, drawdown[i]);
  } else {
    if (episodeMin < -5) recoveryIdxs.push(i);
    episodeMin = 0;
  }
}
const recoveryIdx = recoveryIdxs.find((i) => i > maxDdIdx) ?? null;

const navSeriesData = times.map((tm, i) => [tm, nav[i]]);
const drawdownSeriesData = times.map((tm, i) => [tm, Number(drawdown[i].toFixed(2))]);

const maxDdPct = drawdown[maxDdIdx].toFixed(1);
const MS_PER_DAY = 86400000;
const calendarDays = (from, to) => Math.round((times[to] - times[from]) / MS_PER_DAY);
const declineDays = calendarDays(peakIdx, maxDdIdx);
const statsText =
  recoveryIdx !== null
    ? `Decline: ${declineDays} days · Recovery: ${calendarDays(maxDdIdx, recoveryIdx)} days`
    : `Decline: ${declineDays} days · Recovery: ongoing`;

// NAV axis leaves the lower-middle band free so the trough label stands clear of the NAV line.
const navMin = Math.floor(Math.min(...nav) / 20) * 20 - 20;
const navMax = Math.ceil((navMin + (Math.max(...nav) - navMin) * 1.8) / 20) * 20;

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
const markPointData = [
  {
    name: "Max Drawdown",
    coord: [times[maxDdIdx], drawdown[maxDdIdx]],
    symbol: "circle",
    symbolSize: 18,
    itemStyle: { color: t.palette[4], borderColor: t.pageBg, borderWidth: 3 },
    label: {
      show: true,
      position: "bottom",
      distance: 12,
      color: t.ink,
      fontSize: 15,
      fontWeight: 600,
      formatter: () => `Max drawdown ${maxDdPct}%`,
    },
  },
];
recoveryIdxs.forEach((idx) => {
  markPointData.push({
    name: "Recovery",
    coord: [times[idx], drawdown[idx]],
    symbol: "circle",
    symbolSize: 14,
    itemStyle: { color: t.ink },
    label: { show: true, position: "top", distance: 10, color: t.ink, fontSize: 13, formatter: "Recovery" },
  });
});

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
  tooltip: {
    trigger: "axis",
    confine: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) =>
      `${echarts.time.format(params[0].value[0], "{yyyy}-{MM}-{dd}", true)}<br/>` +
      params
        .map((p) => (p.seriesName === "Drawdown" ? `${p.marker} Drawdown: ${p.value[1]}%` : `${p.marker} NAV: $${p.value[1]}`))
        .join("<br/>"),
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
      min: Math.floor((drawdown[maxDdIdx] - 10) / 5) * 5,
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
      min: navMin,
      max: navMax,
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
