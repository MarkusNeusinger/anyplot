// anyplot.ai
// area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const STAGE = "Stage"; // role: stage
const COUNT = "Cumulative Items"; // role: count

// Data: replace this block with your own records, one object per row
// Simple LCG so the sample data is reproducible without Math.random().
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const days = 90;
const stageNames = ["Backlog", "Analysis", "Development", "Testing", "Done"];
// Daily throughput capacity limiting how many items can advance into each
// stage (Backlog only receives new intake). Testing is the tightest gate, so
// a Development queue builds up in front of it: the CFD bottleneck signature.
const capacity = [null, 7, 7, 4, 4];
const cumulative = stageNames.map(() => []);
for (let d = 0; d < days; d++) {
  const intake = 5 + Math.floor(rand() * 5);
  cumulative[0].push(d === 0 ? intake : cumulative[0][d - 1] + intake);
  for (let s = 1; s < stageNames.length; s++) {
    const prevCount = d === 0 ? 0 : cumulative[s][d - 1];
    const advance = Math.max(capacity[s] + Math.floor(rand() * 3) - 1, 0);
    cumulative[s].push(Math.min(prevCount + advance, cumulative[s - 1][d]));
  }
}
const data = Array.from({ length: days }, (_, d) =>
  stageNames.map((name, s) => ({
    [DATE]: new Date(Date.UTC(2026, 0, 5 + d)).toISOString().slice(0, 10),
    [STAGE]: name,
    [COUNT]: cumulative[s][d],
  }))
).flat();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[STAGE] != null);
const stages = [...new Set(rows.map((d) => d[STAGE]))];
const dayKeys = [...new Set(rows.map((d) => d[DATE]))];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dates = dayKeys.map((k) => {
  const dt = new Date(k);
  return `${MONTHS[dt.getUTCMonth()]} ${String(dt.getUTCDate()).padStart(2, "0")}`;
});
const cum = stages.map((name) =>
  dayKeys.map((k) => rows.find((d) => d[STAGE] === name && d[DATE] === k)?.[COUNT] ?? 0)
);

// Band width (work-in-progress) per stage = its cumulative count minus the
// next stage's cumulative count: the quantity a CFD band encodes.
const wip = cum.map((row, i) => row.map((v, d) => v - (i + 1 < stages.length ? cum[i + 1][d] : 0)));

const stageColor = Object.fromEntries(stages.map((name, i) => [name, t.palette[i % t.palette.length]]));

// A vertical gradient fill (richer near the band's own boundary, softer toward
// the stack) instead of a flat opacity.
const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};
const bandGradient = (hex) =>
  new echarts.graphic.LinearGradient(0, 0, 0, 1, [
    { offset: 0, color: hexToRgba(hex, 0.92) },
    { offset: 1, color: hexToRgba(hex, 0.55) },
  ]);

// Highlight the back half of the run where the Development band visibly widens.
const bottleneckStartDay = Math.floor(dayKeys.length * 0.45);
const bottleneckStage = stages[2];

const chart = echarts.init(document.getElementById("container"));

// Stack bottom-to-top in series order: latest stage at the bottom (closest to
// the axis), earliest on top, as the spec requires.
const stackOrder = [...stages].reverse();

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "area-cumulative-flow · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "cross" },
    valueFormatter: (value) => `${value} items`,
  },
  legend: {
    data: stages,
    top: 66,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 12,
  },
  grid: { left: 90, right: 60, top: 130, bottom: 70, containLabel: true },
  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: false,
    name: DATE,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: COUNT,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: stackOrder.map((name) => ({
    name,
    type: "line",
    stack: "flow",
    data: wip[stages.indexOf(name)],
    symbol: "none",
    lineStyle: { width: 1.5, color: stageColor[name] },
    areaStyle: { color: bandGradient(stageColor[name]) },
    itemStyle: { color: stageColor[name] },
    emphasis: { focus: "series" },
    ...(name === bottleneckStage
      ? {
          markArea: {
            silent: true,
            itemStyle: { color: t.ink, opacity: 0.05 },
            label: {
              show: true,
              position: "insideTop",
              color: t.inkSoft,
              fontSize: 13,
              formatter: `Bottleneck: ${bottleneckStage} WIP widens as Testing throughput caps it`,
            },
            data: [[{ xAxis: dates[bottleneckStartDay] }, { xAxis: dates[dates.length - 1] }]],
          },
        }
      : {}),
  })),
});
