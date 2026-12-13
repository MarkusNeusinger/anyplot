// anyplot.ai
// bar-diverging-likert: Likert Scale Diverging Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUESTION = "question"; // role: question
const STRONGLY_DISAGREE = "strongly_disagree"; // role: strongly_disagree
const DISAGREE = "disagree"; // role: disagree
const NEUTRAL = "neutral"; // role: neutral
const AGREE = "agree"; // role: agree
const STRONGLY_AGREE = "strongly_agree"; // role: strongly_agree

// Data: employee engagement survey, 5-point Likert scale, percentages sum to 100 per question
const data = [
  { [QUESTION]: "Understand role's contribution", [STRONGLY_DISAGREE]: 3, [DISAGREE]: 6, [NEUTRAL]: 9, [AGREE]: 44, [STRONGLY_AGREE]: 38 },
  { [QUESTION]: "Would recommend as workplace", [STRONGLY_DISAGREE]: 4, [DISAGREE]: 7, [NEUTRAL]: 10, [AGREE]: 40, [STRONGLY_AGREE]: 39 },
  { [QUESTION]: "Receive regular feedback", [STRONGLY_DISAGREE]: 5, [DISAGREE]: 9, [NEUTRAL]: 13, [AGREE]: 41, [STRONGLY_AGREE]: 32 },
  { [QUESTION]: "Have needed tools & resources", [STRONGLY_DISAGREE]: 6, [DISAGREE]: 11, [NEUTRAL]: 14, [AGREE]: 39, [STRONGLY_AGREE]: 30 },
  { [QUESTION]: "See growth opportunities", [STRONGLY_DISAGREE]: 6, [DISAGREE]: 12, [NEUTRAL]: 16, [AGREE]: 38, [STRONGLY_AGREE]: 28 },
  { [QUESTION]: "Leadership vision is clear", [STRONGLY_DISAGREE]: 7, [DISAGREE]: 13, [NEUTRAL]: 18, [AGREE]: 36, [STRONGLY_AGREE]: 26 },
  { [QUESTION]: "Feel recognized for work", [STRONGLY_DISAGREE]: 9, [DISAGREE]: 15, [NEUTRAL]: 17, [AGREE]: 34, [STRONGLY_AGREE]: 25 },
  { [QUESTION]: "Workload is manageable", [STRONGLY_DISAGREE]: 10, [DISAGREE]: 17, [NEUTRAL]: 19, [AGREE]: 32, [STRONGLY_AGREE]: 22 },
  { [QUESTION]: "Cross-team collaboration works well", [STRONGLY_DISAGREE]: 18, [DISAGREE]: 24, [NEUTRAL]: 18, [AGREE]: 25, [STRONGLY_AGREE]: 15 },
  { [QUESTION]: "Compensation is fair compared to market", [STRONGLY_DISAGREE]: 48, [DISAGREE]: 30, [NEUTRAL]: 6, [AGREE]: 10, [STRONGLY_AGREE]: 6 },
];

// Plot: reads only data and the constants above
// Sort by net agreement (agree + strongly agree - disagree - strongly disagree), best first.
const net = (d) => d[AGREE] + d[STRONGLY_AGREE] - d[DISAGREE] - d[STRONGLY_DISAGREE];
const rows = [...data].sort((r1, r2) => net(r2) - net(r1));
const questions = rows.map((d) => d[QUESTION]);

// Ordered categories: five steps of the marks diverging ramp (red pole -> grey midpoint -> blue pole).
const rampAt = (stops, x) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const [C_SD, C_D, C_N, C_A, C_SA] = [0, 0.25, 0.5, 0.75, 1].map((x) => rampAt(t.divMarks, x));

const maxExtent = Math.max(
  ...rows.map((d) => d[STRONGLY_DISAGREE] + d[DISAGREE] + d[NEUTRAL] / 2),
  ...rows.map((d) => d[STRONGLY_AGREE] + d[AGREE] + d[NEUTRAL] / 2)
);
// Round up to a multiple of 30 so the axis renders 3 evenly-spaced ticks per side.
const axisExtent = Math.ceil(maxExtent / 30) * 30;

const insideLabel = {
  show: true,
  position: "inside",
  color: "#FFFFFF",
  fontSize: 13,
  formatter: (p) => (Math.abs(p.value) >= 6 ? `${Math.round(Math.abs(p.value))}%` : ""),
};

const step = (name, color, key, sign) => ({
  name,
  type: "bar",
  stack: "likert",
  data: rows.map((d) => sign * d[key]),
  itemStyle: { color },
  label: insideLabel,
});

const series = [
  {
    name: "Neutral",
    type: "bar",
    stack: "likert",
    data: rows.map((d) => -d[NEUTRAL] / 2),
    itemStyle: { color: C_N },
    label: { show: false },
  },
  {
    name: "Neutral",
    type: "bar",
    stack: "likert",
    data: rows.map((d) => d[NEUTRAL] / 2),
    itemStyle: { color: C_N },
    label: {
      show: true,
      position: "inside",
      color: "#FFFFFF",
      fontSize: 13,
      formatter: (p) => (rows[p.dataIndex][NEUTRAL] >= 6 ? `${rows[p.dataIndex][NEUTRAL]}%` : ""),
    },
    markLine: {
      silent: true,
      symbol: "none",
      z: 1,
      lineStyle: { color: t.inkSoft, width: 1 },
      label: { show: false },
      data: [{ xAxis: 0 }],
    },
  },
  step("Disagree", C_D, DISAGREE, -1),
  step("Agree", C_A, AGREE, 1),
  step("Strongly Disagree", C_SD, STRONGLY_DISAGREE, -1),
  step("Strongly Agree", C_SA, STRONGLY_AGREE, 1),
];

const chart = echarts.init(document.getElementById("container"));

const title = "Employee Engagement Survey · bar-diverging-likert · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    data: ["Strongly Disagree", "Disagree", "Neutral", "Agree", "Strongly Agree"],
    top: 70,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 12,
    selectedMode: false,
    icon: "roundRect",
  },
  grid: { left: 440, right: 60, top: 120, bottom: 95, containLabel: false },
  xAxis: {
    type: "value",
    min: -axisExtent,
    max: axisExtent,
    interval: axisExtent / 3,
    name: "Share of responses (%)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${Math.round(Math.abs(v))}%` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    inverse: true,
    data: questions,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series,
});
