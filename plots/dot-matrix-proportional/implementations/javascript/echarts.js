// anyplot.ai
// dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// "muted" semantic anchor (other/rest/neutral) isn't in ANYPLOT_TOKENS — derive it
// from the theme-adaptive hexes in default-style-guide.md "Semantic anchors".
const muted = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
// Sentiment colors looked up by category name, with an Imprint palette fallback.
// The dashed ink border on the negative category is a non-color secondary cue,
// so the two extremes stay distinguishable under red-green color-vision deficiency.
const SEMANTIC = {
  Satisfied: { color: t.palette[0] },
  Neutral: { color: muted },
  Dissatisfied: { color: t.palette[4], dashed: true },
};
const MAJORITY_SHARE = 0.5; // a category above this share of the total is called the majority

// Columns: set these to your data's column names
const CATEGORY = "Response"; // role: category
const COUNT = "Respondents"; // role: count
const TOTAL = "Total respondents"; // role: total

// Data: replace this block with your own records, one object per row
// Customer satisfaction survey: 200 respondents, one dot each.
const data = [
  { [CATEGORY]: "Satisfied", [COUNT]: 118, [TOTAL]: 200 },
  { [CATEGORY]: "Neutral", [COUNT]: 52, [TOTAL]: 200 },
  { [CATEGORY]: "Dissatisfied", [COUNT]: 30, [TOTAL]: 200 },
];

// Plot: reads only data and the constants above
const total = data[0][TOTAL];
const cols = Math.round(Math.sqrt(total * 2)); // 2:1 grid, 20 x 10 for 200 dots
const rows = Math.ceil(total / cols);

// Respondents that belong to no listed category stay in the grid as a neutral remainder.
const listed = data.reduce((sum, d) => sum + d[COUNT], 0);
const categories = data.map((d, i) => ({
  name: d[CATEGORY],
  count: d[COUNT],
  ...(SEMANTIC[d[CATEGORY]] ?? { color: t.palette[i] }),
}));
if (listed < total) categories.push({ name: "Other", count: total - listed, color: muted });

// Fill left-to-right, top-to-bottom; each category is one run of dots.
let cursor = 0;
const series = categories.map((cat) => {
  cat.start = cursor;
  const points = [];
  for (let i = 0; i < cat.count; i += 1) {
    const idx = cursor + i;
    points.push([idx % cols, Math.floor(idx / cols)]);
  }
  cursor += cat.count;
  const pct = Math.round((cat.count / total) * 100);
  return {
    name: `${cat.name} — ${cat.count} (${pct}%)`,
    type: "scatter",
    symbol: "circle",
    symbolSize: 44,
    data: points,
    itemStyle: cat.dashed
      ? { color: cat.color, borderColor: t.ink, borderWidth: 2, borderType: "dashed" }
      : { color: cat.color, borderColor: t.pageBg, borderWidth: 1.5 },
  };
});

// Highlight the majority run (ECharts markArea): one rectangle for its full rows plus
// one for each partial row at its start and end, so every dot of the run is covered.
const majorityIdx = categories.reduce((best, cat, i) => (cat.count > categories[best].count ? i : best), 0);
const majority = categories[majorityIdx];
if (majority.count / total > MAJORITY_SHARE) {
  const first = majority.start;
  const last = majority.start + majority.count - 1;
  const [r0, c0] = [Math.floor(first / cols), first % cols];
  const [r1, c1] = [Math.floor(last / cols), last % cols];
  const rect = (xa, ya, xb, yb) => [
    { xAxis: xa - 0.5, yAxis: ya - 0.5 },
    { xAxis: xb + 0.5, yAxis: yb + 0.5 },
  ];
  const areas = [];
  if (r0 === r1) {
    areas.push(rect(c0, r0, c1, r0));
  } else {
    const fullFrom = c0 === 0 ? r0 : r0 + 1;
    const fullTo = c1 === cols - 1 ? r1 : r1 - 1;
    if (fullFrom <= fullTo) areas.push(rect(0, fullFrom, cols - 1, fullTo));
    if (c0 > 0) areas.push(rect(c0, r0, cols - 1, r0));
    if (c1 < cols - 1) areas.push(rect(0, r1, c1, r1));
  }
  series[majorityIdx].markArea = {
    silent: true,
    itemStyle: { color: majority.color, opacity: 0.1 },
    label: {
      show: true,
      position: "top",
      color: t.ink,
      fontSize: 20,
      fontWeight: 600,
      formatter: `Majority — ${Math.round((majority.count / total) * 100)}%`,
    },
    data: areas.map((area, i) => (i === 0 ? area : [{ ...area[0], label: { show: false } }, area[1]])),
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "dot-matrix-proportional · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    bottom: 20,
    left: "center",
    itemGap: 32,
    itemWidth: 16,
    itemHeight: 16,
    icon: "circle",
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 90, right: 90, top: 150, bottom: 110 },
  xAxis: {
    type: "value",
    min: -0.6,
    max: cols - 0.4,
    show: false,
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: -0.6,
    max: rows - 0.4,
    inverse: true,
    show: false,
    splitLine: { show: false },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => p.seriesName,
  },
  series,
});
