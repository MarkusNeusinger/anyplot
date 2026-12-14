// anyplot.ai
// step-basic: Basic Step Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time of Day"; // role: x
const SETPOINT = "Setpoint Temperature (°C)"; // role: y

// Data: replace this block with your own records, one object per row
// Thermostat setpoint schedule: the setpoint is set at each hour and holds
// constant until the next scheduled change — a textbook step function.
const scheduledSetpoint = (hour) => {
  if (hour < 6) return 17; // night setback
  if (hour < 9) return 21; // morning occupied
  if (hour < 16) return 19; // daytime away (energy saving)
  if (hour < 22) return 22; // evening occupied
  return 17; // night setback
};
const data = Array.from({ length: 25 }, (_, hour) => ({
  [TIME]: `${String(hour).padStart(2, "0")}:00`,
  [SETPOINT]: scheduledSetpoint(hour),
}));

// Plot: reads only data and the constants above
const values = data.map((d) => d[SETPOINT]).filter((v) => v != null);
const labelStep = Math.ceil(data.length / 9);

// Markers only at the rows where the setpoint actually changes.
const seriesData = data.map((d, i) => {
  const isChange = i === 0 || d[SETPOINT] !== data[i - 1][SETPOINT];
  return { value: d[SETPOINT], symbol: "circle", symbolSize: isChange ? 14 : 0 };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "step-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: { trigger: "axis" },
  grid: { left: 110, right: 60, top: 110, bottom: 90 },
  xAxis: {
    type: "category",
    data: data.map((d) => d[TIME]),
    name: TIME,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      interval: (index) => index % labelStep === 0,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SETPOINT,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor(Math.min(...values)) - 2,
    max: Math.ceil(Math.max(...values)) + 2,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      step: "end",
      data: seriesData,
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
    },
  ],
});
