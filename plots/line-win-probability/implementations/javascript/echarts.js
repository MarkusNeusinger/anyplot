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
// Home-team win probability by game minute, interpolated between key turning points
const keyPoints = [
  [0, 50], [8, 65], [18, 50], [23, 40],
  [30, 32], [37, 18], [43, 38], [49, 55], [54, 72], [60, 85],
];
// Each labeled event adds 7 (TD) or 3 (FG) to the running score
const scoringEvents = { 8: "TD 7–0", 23: "TD 7–7", 37: "TD 7–14", 49: "TD 14–14", 54: "FG 17–14" };
const data = [];
for (let i = 0; i < keyPoints.length - 1; i++) {
  const [x0, y0] = keyPoints[i];
  const [x1, y1] = keyPoints[i + 1];
  const steps = Math.max(4, Math.round((x1 - x0) * 2));
  for (let s = 0; s < steps; s++) {
    const f = s / steps;
    const minute = +(x0 + (x1 - x0) * f).toFixed(2);
    data.push({
      [GAME_TIME]: minute,
      [WIN_PROB]: +(y0 + (y1 - y0) * f).toFixed(1),
      [EVENT]: scoringEvents[minute] ?? null,
    });
  }
}
data.push({ [GAME_TIME]: 60, [WIN_PROB]: 85, [EVENT]: null });

// Plot: reads only data and the constants above
const BASELINE = 50;
const lineData = data.map((d) => [d[GAME_TIME], d[WIN_PROB]]);
const homeAreaData = data.map((d) => [d[GAME_TIME], Math.max(d[WIN_PROB], BASELINE)]);
const awayAreaData = data.map((d) => [d[GAME_TIME], Math.min(d[WIN_PROB], BASELINE)]);
const xMax = Math.max(...data.map((d) => d[GAME_TIME]));
const eventMarks = data
  .filter((d) => d[EVENT] != null)
  .map((d) => {
    const home = d[WIN_PROB] > BASELINE;
    const color = home ? t.palette[0] : t.palette[4];
    return {
      coord: [d[GAME_TIME], d[WIN_PROB]],
      itemStyle: { color },
      label: { show: true, formatter: d[EVENT], color, fontSize: 13, fontWeight: "700", position: home ? "top" : "bottom" },
    };
  });

// Title with proportional font scaling
const titleText = "Win Probability · line-win-probability · javascript · echarts · anyplot.ai";
const titleFs = Math.max(14, Math.round(22 * Math.min(1, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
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
      fontSize: 13,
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
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  series: [
    // Away team fill — below 50% (Ravens)
    {
      name: "Wolves (Away)",
      type: "line",
      data: awayAreaData,
      symbol: "none",
      lineStyle: { width: 0 },
      itemStyle: { color: t.palette[4] },
      areaStyle: { color: t.palette[4], opacity: 0.28, origin: BASELINE },
      z: 1,
      silent: true,
    },
    // Home team fill — above 50% (Falcons)
    {
      name: "Gulls (Home)",
      type: "line",
      data: homeAreaData,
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
              fontSize: 13,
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
        symbolSize: 10,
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
