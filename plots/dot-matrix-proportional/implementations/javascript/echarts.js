// anyplot.ai
// dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// "muted" semantic anchor (other/rest/neutral) isn't in ANYPLOT_TOKENS — derive it
// from the theme-adaptive hexes in default-style-guide.md "Semantic anchors".
const muted = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const CATEGORY = "Response"; // role: category
const COUNT = "Respondents"; // role: count
const TOTAL = "Survey size"; // role: total

// Data: customer satisfaction survey, one record per response category
const data = [
  { [CATEGORY]: "Satisfied", [COUNT]: 118, [TOTAL]: 200 },
  { [CATEGORY]: "Neutral", [COUNT]: 52, [TOTAL]: 200 },
  { [CATEGORY]: "Dissatisfied", [COUNT]: 30, [TOTAL]: 200 },
];

// Plot: dots fill the grid left-to-right, top-to-bottom, one dot per respondent
const cols = 20;
const total = Math.max(data.reduce((sum, d) => sum + d[COUNT], 0), ...data.map((d) => d[TOTAL] ?? 0));
const rows = Math.ceil(total / cols);
// Sentiment semantic exception: positive -> Imprint green, neutral -> muted anchor,
// negative -> Imprint red; further categories continue through the palette.
const colors = [t.palette[0], muted, t.palette[4], t.palette[1], t.palette[2], t.palette[3], t.palette[5], t.palette[6], t.palette[7]];
const lastIndex = data.length - 1;

let cursor = 0;
const runs = [];
const series = data.map((d, k) => {
  const points = [];
  for (let i = 0; i < d[COUNT]; i += 1) {
    const idx = cursor + i;
    points.push([idx % cols, Math.floor(idx / cols)]);
  }
  runs.push({ start: cursor, end: cursor + d[COUNT] - 1 });
  cursor += d[COUNT];
  const pct = Math.round((d[COUNT] / total) * 100);
  // A dashed ink border on the last (negative) run is a non-color cue that keeps
  // the red and green extremes apart under color-vision deficiency.
  return {
    name: `${d[CATEGORY]} — ${d[COUNT]} (${pct}%)`,
    type: "scatter",
    symbol: "circle",
    symbolSize: 44,
    data: points,
    itemStyle:
      k === lastIndex
        ? { color: colors[k], opacity: 1, borderColor: t.ink, borderWidth: 2, borderType: "dashed" }
        : { color: colors[k], opacity: 1, borderColor: t.pageBg, borderWidth: 1.5 },
  };
});

// Highlight the whole majority run: a band for each row it touches, merged where
// rows are full (markArea only draws rectangles).
const majorityIdx = data.reduce((best, d, k) => (d[COUNT] > data[best][COUNT] ? k : best), 0);
const { start, end } = runs[majorityIdx];
const r0 = Math.floor(start / cols);
const r1 = Math.floor(end / cols);
const c0 = start % cols;
const c1 = end % cols;
const area = (xa, ya, xb, yb) => [
  { xAxis: xa - 0.5, yAxis: ya - 0.5 },
  { xAxis: xb + 0.5, yAxis: yb + 0.5 },
];
const bands = [];
if (r0 === r1) {
  bands.push(area(c0, r0, c1, r1));
} else {
  const fullFrom = c0 === 0 ? r0 : r0 + 1;
  const fullTo = c1 === cols - 1 ? r1 : r1 - 1;
  if (c0 !== 0) bands.push(area(c0, r0, cols - 1, r0));
  if (fullTo >= fullFrom) bands.push(area(0, fullFrom, cols - 1, fullTo));
  if (c1 !== cols - 1) bands.push(area(0, r1, c1, r1));
}
const majorityLabel = {
  show: true,
  position: "top",
  color: t.ink,
  fontSize: 18,
  fontWeight: 500,
  distance: 8,
  formatter: `Majority — ${Math.round((data[majorityIdx][COUNT] / total) * 100)}%`,
};
// only the first band carries the label, so it appears once
bands.forEach((band, i) => {
  band[0].label = i === 0 ? majorityLabel : { show: false };
});
series[majorityIdx].markArea = {
  silent: true,
  itemStyle: { color: colors[majorityIdx], opacity: 0.08 },
  data: bands,
};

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
  grid: { left: 90, right: 90, top: 140, bottom: 110 },
  xAxis: {
    type: "value",
    min: -0.5,
    max: cols - 0.5,
    show: false,
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: -0.5,
    max: rows - 0.5,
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
