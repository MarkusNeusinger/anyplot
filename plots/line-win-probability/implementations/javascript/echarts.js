// anyplot.ai
// line-win-probability: Win Probability Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GAME_TIME = "Game Time (minutes)"; // role: game_time
const WIN_PROB = "Home Win Probability"; // role: win_probability
const EVENT = "Event"; // role: event

// Data: fictional comeback — Harbor Gulls (home) vs Summit Wolves (away).
// One row per half minute; home win probability is a logistic curve of the lead
// divided by the square root of the time left, plus at most 3 points of noise.
const TOTAL_MINUTES = 60;
// [minute, label, home score, away score]
const scores = [
  [8, "TD 7–0", 7, 0],
  [23, "TD 7–7", 7, 7],
  [37, "TD 7–14", 7, 14],
  [49, "TD 14–14", 14, 14],
  [54, "FG 17–14", 17, 14],
];
const makeLcg = (seed) => {
  let s = seed;
  return () => ((s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296);
};
const rand = makeLcg(7);
const data = Array.from({ length: TOTAL_MINUTES * 2 + 1 }, (_, i) => {
  const minute = i / 2;
  const last = scores.filter((s) => s[0] <= minute).pop();
  const lead = last ? last[2] - last[3] : 0;
  const timeLeft = TOTAL_MINUTES - minute;
  const noise = (rand() * 2 - 1) * 3;
  const isScore = scores.some((s) => s[0] === minute);
  let prob = 100 / (1 + Math.exp(-lead / Math.sqrt(timeLeft || 1)));
  if (timeLeft === 0) prob = 100;
  else if (!isScore && minute > 0) prob = Math.min(100, Math.max(0, prob + noise));
  return { [GAME_TIME]: minute, [WIN_PROB]: +prob.toFixed(1), [EVENT]: isScore ? last[1] : null };
});

// Plot: reads only data and the constants above
const BASELINE = 50;
const lineData = data.map((d) => [d[GAME_TIME], d[WIN_PROB]]);
const homeAreaData = data.map((d) => [d[GAME_TIME], Math.max(d[WIN_PROB], BASELINE)]);
const awayAreaData = data.map((d) => [d[GAME_TIME], Math.min(d[WIN_PROB], BASELINE)]);
const xMax = Math.max(...data.map((d) => d[GAME_TIME]));
const eventMarks = data
  .map((d, i) => ({ d, home: i > 0 && d[WIN_PROB] > data[i - 1][WIN_PROB] }))
  .filter(({ d }) => d[EVENT] != null)
  .map(({ d, home }) => {
    return {
      coord: [d[GAME_TIME], d[WIN_PROB]],
      itemStyle: { color: home ? t.palette[0] : t.palette[4] },
      label: {
        show: true,
        formatter: d[EVENT],
        color: t.ink,
        fontSize: 14,
        fontWeight: "700",
        position: home ? "top" : "bottom",
        align: "right",
        offset: [-8, home ? -6 : 6],
      },
    };
  });

// Title with proportional font scaling
const titleText = "Win Probability · line-win-probability · javascript · echarts · anyplot.ai";
const titleFs = Math.max(14, Math.round(22 * Math.min(1, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  tooltip: {
    trigger: "axis",
    formatter: (p) => {
      const d = p.find((x) => x.seriesIndex === 2) ?? p[0];
      return `Minute ${d.value[0]}: home win probability ${d.value[1]}%`;
    },
  },
  backgroundColor: "transparent",
  color: t.palette,

  title: {
    text: titleText,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },

  legend: {
    data: [
      { name: "Gulls (Home)", icon: "roundRect" },
      { name: "Wolves (Away)", icon: "roundRect" },
    ],
    right: 40,
    bottom: 20,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 22,
    itemHeight: 12,
    itemGap: 28,
  },

  grid: { left: 92, right: 40, top: 90, bottom: 80 },

  xAxis: {
    type: "value",
    name: GAME_TIME,
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: 0,
    max: xMax,
    interval: 15,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => ({ 0: "Kickoff", 15: "Q2", 30: "Half", 45: "Q4", 60: "Final" }[v] ?? ""),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    name: WIN_PROB,
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: 0,
    max: 100,
    interval: 25,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  series: [
    // Away team fill — below 50% (Wolves)
    {
      name: "Wolves (Away)",
      type: "line",
      data: awayAreaData,
      tooltip: { show: false },
      symbol: "none",
      lineStyle: { width: 0 },
      itemStyle: { color: t.palette[4] },
      areaStyle: { color: t.palette[4], opacity: 0.28, origin: BASELINE },
      z: 1,
      silent: true,
    },
    // Home team fill — above 50% (Gulls)
    {
      name: "Gulls (Home)",
      type: "line",
      data: homeAreaData,
      tooltip: { show: false },
      symbol: "none",
      lineStyle: { width: 0 },
      itemStyle: { color: t.palette[0] },
      areaStyle: { color: t.palette[0], opacity: 0.28, origin: BASELINE },
      z: 1,
      silent: true,
    },
    // Main win-probability line with annotations
    {
      type: "line",
      data: lineData,
      symbol: "none",
      lineStyle: { width: 2.5, color: t.ink },
      z: 3,
      markLine: {
        silent: true,
        symbol: "none",
        data: [
          // 50% reference
          {
            yAxis: BASELINE,
            lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
            label: {
              show: true,
              position: "insideEndBottom",
              formatter: "Even",
              color: t.inkSoft,
              fontSize: 14,
            },
          },
          // Quarter dividers
          { xAxis: 15, lineStyle: { color: t.grid, type: "solid", width: 1 }, label: { show: false } },
          { xAxis: 30, lineStyle: { color: t.grid, type: "solid", width: 1 }, label: { show: false } },
          { xAxis: 45, lineStyle: { color: t.grid, type: "solid", width: 1 }, label: { show: false } },
        ],
      },
      markPoint: {
        silent: true,
        symbol: "circle",
        symbolSize: 14,
        data: eventMarks,
      },
    },
  ],

  graphic: [
    {
      type: "text",
      z: 5,
      style: {
        text: "Final: Gulls 17 – Wolves 14",
        fill: t.ink,
        fontSize: 16,
        fontWeight: "600",
        x: 1200,
        y: 106,
        textAlign: "right",
      },
    },
  ],
});
