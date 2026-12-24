// anyplot.ai
// dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const MAX_STEPS_PER_VALUE = 40; // more distinct steps than this on the line → equal bins instead
const TARGET_BINS = 25; // rough number of bins when values are binned
const GROUP_GAP = 2.2; // empty rows (in dot diameters) between neighbouring groups

// Columns: set these to your data's column names
const CLUTCH_SIZE = "Clutch size (eggs per nest)"; // role: value
const WOODLAND = "Woodland"; // role: group

// Data: replace this block with your own records, one object per row
const oak = [9, 10, 8, 11, 9, 10, 12, 9, 8, 10, 11, 9, 10, 7, 9, 11, 10, 8, 12, 10, 9, 11, 13, 10, 9, 8, 10, 11, 9, 10, 12, 8, 10, 9];
const pine = [7, 6, 8, 7, 5, 7, 8, 6, 7, 9, 6, 7, 8, 5, 7, 6, 8, 7, 4, 7, 6, 8, 7, 9, 6, 7, 8, 14];
const data = [
  ...oak.map((v) => ({ [WOODLAND]: "Oak woodland", [CLUTCH_SIZE]: v })),
  ...pine.map((v) => ({ [WOODLAND]: "Pine plantation", [CLUTCH_SIZE]: v })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CLUTCH_SIZE] != null && Number.isFinite(Number(d[CLUTCH_SIZE])));
const groups = [...new Set(rows.map((d) => d[WOODLAND] ?? "All"))];
const values = rows.map((d) => Number(d[CLUTCH_SIZE]));
const vMin = Math.min(...values);
const vMax = Math.max(...values);

// Recording step: the smallest gap between distinct values
const uniq = [...new Set(values)].sort((a, b) => a - b);
const gaps = uniq.slice(1).map((v, i) => +(v - uniq[i]).toPrecision(10)).filter((g) => g > 0);
const step = gaps.length ? Math.min(...gaps) : 1;
const perValue = (vMax - vMin) / step <= MAX_STEPS_PER_VALUE;

// Bin width: the recording step for coarse values, else a round 1-2-5 width
const rawWidth = (vMax - vMin) / TARGET_BINS || 1;
const mag = 10 ** Math.floor(Math.log10(rawWidth));
const niceWidth = [1, 2, 5, 10].map((m) => m * mag).find((w) => w >= rawWidth);
const binWidth = perValue ? step : niceWidth;
const origin = perValue ? vMin : Math.floor(vMin / binWidth) * binWidth;
// A value on a bin border falls into the right-hand bin (floor)
const binCenter = (v) =>
  perValue ? vMin + Math.round((v - vMin) / step) * step : origin + (Math.floor((v - origin) / binWidth) + 0.5) * binWidth;

// Stack the dots: k-th dot of a bin sits k rows above its group's baseline
const stacks = groups.map((g) => {
  const counts = new Map();
  return rows
    .filter((d) => (d[WOODLAND] ?? "All") === g)
    .map((d) => {
      const c = binCenter(Number(d[CLUTCH_SIZE]));
      const k = counts.get(c) ?? 0;
      counts.set(c, k + 1);
      return { x: c, level: k, value: Number(d[CLUTCH_SIZE]) };
    });
});
const tallest = stacks.map((s) => Math.max(...s.map((p) => p.level + 1)));

// Pixel geometry: one dot diameter is one unit on the vertical axis, so dots stay round
const grid = { left: 300, right: 70, top: 140, bottom: 110 };
const plotW = SIZE.width - grid.left - grid.right;
const plotH = SIZE.height - grid.top - grid.bottom;
const centers = stacks.flat().map((p) => p.x);
// Axis ends one step beyond the data, on recorded values (per value) or on bin borders (binned)
const pad = perValue ? binWidth : binWidth * 1.5;
const xMin = Math.min(...centers) - pad;
const xMax = Math.max(...centers) + pad;
const pxPerUnitX = plotW / (xMax - xMin);
const rowsNeeded = tallest.reduce((a, b) => a + b, 0) + GROUP_GAP * (groups.length - 1) + 0.6;
const dot = Math.min(binWidth * pxPerUnitX, plotH / rowsNeeded);
const yTop = plotH / dot;

// Baselines from the top group down; the last group sits on the number line
const baselines = [];
let below = 0;
for (let i = groups.length - 1; i >= 0; i--) {
  baselines[i] = below;
  below += tallest[i] + GROUP_GAP;
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Great Tit Clutches · dot-stacked · javascript · echarts · anyplot.ai",
    subtext: perValue
      ? "One dot is one nest · one stack per clutch size"
      : `One dot is one nest · bin width: ${+binWidth.toPrecision(6)} (${CLUTCH_SIZE})`,
    left: "center",
    top: 24,
    itemGap: 14,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid,
  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    minInterval: binWidth,
    interval: perValue && (xMax - xMin) / binWidth <= 24 ? binWidth : undefined,
    name: CLUTCH_SIZE,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      showMinLabel: false,
      showMaxLabel: false,
      formatter: (v) => +v.toPrecision(6),
    },
    axisLine: { lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: { type: "value", min: 0, max: yTop, show: false },
  series: groups.map((g, i) => ({
    type: "scatter",
    name: g,
    symbol: "circle",
    symbolSize: dot,
    itemStyle: { color: t.palette[i], opacity: 1, borderColor: t.pageBg, borderWidth: 1.5 },
    data: stacks[i].map((p) => [p.x, baselines[i] + p.level + 0.5, p.value]),
    markLine: {
      silent: true,
      symbol: "none",
      lineStyle: { color: t.inkSoft, type: "solid", width: 1.5 },
      label: {
        position: "start",
        distance: 18,
        formatter: `${g} (n = ${stacks[i].length})`,
        color: t.ink,
        fontSize: 17,
        fontWeight: 600,
      },
      data: [{ yAxis: baselines[i] }],
    },
  })),
  tooltip: { trigger: "item", formatter: (p) => `${p.seriesName}<br/>${CLUTCH_SIZE}: ${p.value[2]}` },
});
