// anyplot.ai
// heatmap-missingness: Missing Data Matrix (Nullity Matrix)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const BUILD = "Build";  // role: record
const VARIABLES = [
  "Commit SHA",
  "Branch",
  "Author",
  "Duration (s)",
  "Tests failed",
  "Coverage (%)",
  "Peak memory (MB)",
  "CPU time (s)",
  "Cache hit",
  "Finished at",
];  // role: variable_

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const branches = ["main", "release/2.4", "feature/auth", "fix/cache-key"];
  const authors = ["dev-ana", "dev-kofi", "dev-lin", "dev-mira", "dev-sam"];
  const rows = [];
  for (let i = 1; i <= 200; i++) {
    // builds 118-141 ran while the runner metrics agent was down
    const agentDown = i >= 118 && i <= 141;
    const canceled = rand() < 0.04;
    const failedTests = rand() < 0.15 ? 1 + Math.floor(rand() * 6) : 0;
    rows.push({
      [BUILD]: i,
      "Commit SHA": Math.floor(rand() * 0xfffffff).toString(16).padStart(7, "0"),
      "Branch": rand() < 0.03 ? null : branches[Math.floor(rand() * branches.length)],
      "Author": rand() < 0.08 ? null : authors[Math.floor(rand() * authors.length)],
      "Duration (s)": canceled ? null : Math.round(380 + rand() * 260),
      "Tests failed": canceled ? null : failedTests,
      "Coverage (%)": canceled || failedTests > 0 || rand() < 0.05 ? null : Math.round(780 + rand() * 90) / 10,
      "Peak memory (MB)": agentDown || rand() < 0.03 ? null : Math.round(1800 + rand() * 1400),
      "CPU time (s)": agentDown || rand() < 0.03 ? null : Math.round(900 + rand() * 700),
      "Cache hit": agentDown || rand() < 0.06 ? null : rand() < 0.7,
      "Finished at": canceled ? null : new Date(Date.UTC(2026, 10, 1) + i * 3.4 * 3600 * 1000).toISOString(),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const records = data.map((d) => String(d[BUILD]));
const isPresent = (v) => v != null && v !== "";
const presentCells = [];
const missingCells = [];
data.forEach((d, i) => {
  VARIABLES.forEach((v, j) => (isPresent(d[v]) ? presentCells : missingCells).push([j, i, 1]));
});
const shares = VARIABLES.map((v) => data.filter((d) => isPresent(d[v])).length / data.length);
const presentPerRecord = data.map((d, i) => [VARIABLES.filter((v) => isPresent(d[v])).length, i]);
const labelStep = Math.max(1, Math.ceil(records.length / 10));

const chart = echarts.init(document.getElementById("container"));
const title = "CI Build Log · heatmap-missingness · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: title,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: Math.round(22 * Math.min(1, 67 / title.length)), fontWeight: 600 },
  },
  legend: {
    top: 58,
    left: "center",
    itemWidth: 26,
    itemHeight: 16,
    itemGap: 32,
    textStyle: { color: t.ink, fontSize: 16 },
    data: [
      { name: "Present", itemStyle: { color: t.palette[0] } },
      { name: "Missing", itemStyle: { color: t.pageBg, borderColor: t.inkSoft, borderWidth: 1.5 } },
    ],
  },
  grid: [
    { left: 90, right: 190, top: 150, bottom: 100 },
    { right: 40, width: 110, top: 150, bottom: 100 },
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "category",
      position: "top",
      data: VARIABLES,
      z: 10,
      axisTick: { show: false },
      axisLine: { show: false },
      axisLabel: { color: t.ink, fontSize: 14, interval: 0, rotate: 0, margin: 10, width: 100, overflow: "break" },
      splitLine: { show: true, interval: 0, lineStyle: { color: t.pageBg, width: 5 } },
    },
    {
      gridIndex: 0,
      type: "category",
      position: "bottom",
      data: VARIABLES,
      axisTick: { show: false },
      axisLine: { show: false },
      axisLabel: {
        interval: 0,
        margin: 12,
        fontSize: 15,
        fontWeight: 600,
        color: t.ink,
        formatter: (_, j) => `${Math.round(shares[j] * 100)}%`,
      },
      name: "Share of present values per column",
      nameLocation: "middle",
      nameGap: 46,
      nameTextStyle: { color: t.ink, fontSize: 16 },
    },
    {
      gridIndex: 1,
      type: "value",
      position: "bottom",
      min: 0,
      max: VARIABLES.length,
      interval: VARIABLES.length,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      splitLine: { show: true, lineStyle: { color: t.grid } },
      name: "Columns present",
      nameLocation: "middle",
      nameGap: 46,
      nameTextStyle: { color: t.ink, fontSize: 16 },
    },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: records,
      inverse: true,
      name: BUILD,
      nameLocation: "middle",
      nameGap: 56,
      nameRotate: 90,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisTick: { show: false },
      axisLine: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 14, interval: (i) => i % labelStep === 0 },
    },
    {
      gridIndex: 1,
      type: "category",
      data: records,
      inverse: true,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisLabel: { show: false },
    },
  ],
  series: [
    {
      name: "Present",
      type: "heatmap",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: presentCells,
      itemStyle: { color: t.palette[0] },
      emphasis: { disabled: true },
    },
    {
      name: "Missing",
      type: "heatmap",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: missingCells,
      itemStyle: { color: t.pageBg },
      emphasis: { disabled: true },
    },
    {
      name: "Columns present",
      type: "line",
      xAxisIndex: 2,
      yAxisIndex: 1,
      data: presentPerRecord,
      step: "middle",
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 2 },
      areaStyle: { color: t.palette[0], opacity: 0.25 },
    },
  ],
});
