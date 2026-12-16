// anyplot.ai
// bubble-basic: Basic Bubble Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-30

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const RD_SPEND = "R&D Investment ($M)"; // role: x
const GROWTH = "Revenue Growth Rate (%)"; // role: y
const MARKET_INDEX = "Relative Market Index";// role: size

// Data: replace this block with your own records, one object per row
// Tiny fixed-seed LCG: the browser has no seeded RNG.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Market analysis: R&D investment vs. revenue growth, bubble size = a relative
// market-strength index (0-100 scale, scored independently per company).
const rows = [];
for (let i = 0; i < 65; i++) {
  const rdSpend = 5 + rand() * 95;
  const noise = (rand() - 0.5) * 30;
  const rawGrowth = 3 + rdSpend * 0.18 + noise;
  // Soft floor: non-positive growth settles at a small random value instead of a hard clamp.
  const growthRate = rawGrowth > 1 ? rawGrowth : 0.3 + rand() * 1.7;
  const marketIndex = 10 + rand() * 90;
  rows.push([rdSpend, growthRate, marketIndex]);
}

// Deliberate outliers that break the x/y trend.
rows[3] = [88, 5, 71]; // heavy spend, weak growth
rows[17] = [9, 46, 24]; // tiny spend, breakout growth
rows[41] = [61, 3, 85]; // large but stagnant market leader

const data = rows.map(([rd, growth, index]) => ({
  [RD_SPEND]: rd,
  [GROWTH]: growth,
  [MARKET_INDEX]: index,
}));

// Plot: reads only data and the constants above
const indexValues = data.map((d) => d[MARKET_INDEX]);
const indexMin = Math.min(...indexValues);
const indexMax = Math.max(...indexValues);
const growthValues = data.map((d) => d[GROWTH]);
// Round axis ends: floor one step below the lowest growth, ceiling above the highest.
const yMin = Math.floor(Math.min(...growthValues) / 10) * 10 - 10;
const yMax = Math.ceil(Math.max(...growthValues) / 10) * 10;

// Diameter scales with sqrt(value) so on-screen AREA is proportional to the index.
const minDiameter = 14;
const maxDiameter = 92;
const sizeScale = maxDiameter / Math.sqrt(indexMax);
function diameterFor(value) {
  return Math.max(minDiameter, sizeScale * Math.sqrt(value));
}

// Painter's order: largest first, so small bubbles stay on top.
const orderedBubbles = data
  .map((d) => [d[RD_SPEND], d[GROWTH], d[MARKET_INDEX]])
  .sort((a, b) => b[2] - a[2]);

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Size legend (three reference bubbles drawn as graphic elements) -------
const legendCx = size.width - 105;
const legendSamples = [
  { value: indexMin, cy: size.height * 0.26 },
  { value: (indexMin + indexMax) / 2, cy: size.height * 0.48 },
  { value: indexMax, cy: size.height * 0.72 },
];

const legendGraphics = [
  {
    type: "text",
    left: legendCx - 100,
    top: size.height * 0.14,
    style: {
      text: MARKET_INDEX,
      fill: t.inkSoft,
      fontSize: 16,
      fontWeight: "bold",
    },
  },
  ...legendSamples.map((sample) => {
    const r = diameterFor(sample.value) / 2;
    return {
      type: "circle",
      shape: { cx: legendCx, cy: sample.cy, r },
      style: { fill: t.palette[0], opacity: 0.68, stroke: t.pageBg, lineWidth: 1.5 },
    };
  }),
  ...legendSamples.map((sample) => ({
    type: "text",
    left: legendCx + maxDiameter / 2 + 14,
    top: sample.cy - 9,
    style: {
      text: `${Math.round(sample.value)}`,
      fill: t.inkSoft,
      fontSize: 16,
    },
  })),
];

// --- Option ------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bubble-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 100, right: 210, top: 110, bottom: 100 },
  xAxis: {
    type: "value",
    name: RD_SPEND,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: GROWTH,
    nameLocation: "middle",
    nameGap: 55,
    // Floor one round step below zero so near-zero bubbles stay inside the
    // frame; the x axis line is pinned to that floor and the sub-zero tick
    // label is blanked, so the visible scale still runs 0-50.
    min: yMin,
    max: yMax,
    interval: 10,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => (v < 0 ? "" : `${v}`) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "scatter",
      data: orderedBubbles,
      symbolSize: (value) => diameterFor(value[2]),
      itemStyle: {
        color: t.palette[0],
        opacity: 0.68,
        borderColor: t.pageBg,
        borderWidth: 1.5,
      },
    },
  ],
  graphic: legendGraphics,
});
