// anyplot.ai
// line-stepwise: Step Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOURS = "Time (hours)"; // role: x
const SETPOINT = "Target Temperature (°C)"; // role: y

// Data: smart thermostat setpoint schedule. The setpoint changes at a handful
// of events per day and holds until the next event, sampled across 8 days.
const dailySchedule = [
  [0, 18],
  [5.5, 19],
  [6.5, 21],
  [8, 18],
  [17, 20],
  [18.5, 22],
  [22, 18],
];
const data = Array.from({ length: 8 }, (_, day) =>
  dailySchedule.map(([hourOfDay, tempC]) => ({ [HOURS]: day * 24 + hourOfDay, [SETPOINT]: tempC })),
).flat();

// Plot: reads only data and the constants above
const hours = data.map((d) => d[HOURS]);
const temps = data.map((d) => d[SETPOINT]);
const peak = Math.max(...temps);
const lastDay = Math.ceil(Math.max(...hours) / 24);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-stepwise · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const p = params[0];
      const h = p.value[0];
      const day = Math.floor(h / 24) + 1;
      const hourOfDay = h % 24;
      const hh = String(Math.floor(hourOfDay)).padStart(2, "0");
      const mm = String(Math.round((hourOfDay % 1) * 60)).padStart(2, "0");
      return `Day ${day}, ${hh}:${mm} → ${p.value[1]}°C`;
    },
  },
  grid: { left: 90, right: 60, top: 100, bottom: 80 },
  xAxis: {
    type: "value",
    name: "Time (days)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: lastDay * 24,
    interval: 24,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `Day ${v / 24 + 1}` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SETPOINT,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.min(...temps) - 2,
    max: peak + 2,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}°C" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      data: data.map((d) => [d[HOURS], d[SETPOINT]]),
      step: "end",
      symbol: "circle",
      symbolSize: 5,
      lineStyle: { color: t.palette[0], width: 3.5 },
      itemStyle: { color: t.palette[0] },
      areaStyle: { color: t.palette[0], opacity: 0.12 },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          color: t.inkSoft,
          fontSize: 12,
          position: "insideEndTop",
          formatter: `Peak setpoint: ${peak}°C`,
        },
        data: [{ yAxis: peak }],
      },
    },
  ],
});
