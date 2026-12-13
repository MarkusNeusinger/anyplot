// anyplot.ai
// bubble-basic: Basic Bubble Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-30

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const RD_SPEND = "R&D Investment ($M)"; // role: x
const GROWTH = "Revenue Growth Rate (%)"; // role: y
const MARKET_INDEX = "Relative Market Index"; // role: size

// Data: replace this block with your own records, one object per row
// Market analysis: R&D investment vs. revenue growth, bubble size = a relative
// market-strength index (10-100 scale, scored independently per company).
// Tiny fixed-seed LCG — the browser has no seeded RNG.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const rows = [];
for (let i = 0; i < 65; i++) {
  const rdSpend = 5 + rand() * 95;
  const noise = (rand() - 0.5) * 36; // wide noise band so the trend isn't a tight line
  const rawGrowth = 4 + rdSpend * 0.28 + noise;
  // Soft floor: non-positive growth settles at a small randomized value
  // instead of a hard clamp, so the low-R&D cluster does not pile up at one y.
  const growth = rawGrowth > 1 ? rawGrowth : 0.3 + rand() * 1.7;
  const marketIndex = 10 + rand() * 90;
  rows.push([rdSpend, growth, marketIndex]);
}
// A few deliberate outliers break the trend: heavy R&D spend does not
// guarantee growth, and a small agile spender can still break out.
rows[3] = [88, 5, 71]; // legacy incumbent: heavy spend, weak growth
rows[17] = [9, 46, 24]; // agile startup: tiny spend, breakout growth
rows[41] = [61, 3, 85]; // large but stagnant market leader
const data = rows.map(([x, y, s]) => ({
  [RD_SPEND]: Math.round(x * 10) / 10,
  [GROWTH]: Math.round(y * 10) / 10,
  [MARKET_INDEX]: Math.round(s * 10) / 10,
}));

// Plot: reads only data and the constants above
const indexValues = data.map((d) => d[MARKET_INDEX]).filter((v) => v != null);
const indexMin = Math.min(...indexValues);
const indexMax = Math.max(...indexValues);

// Scale bubble diameter by sqrt(value) so on-screen AREA (not radius) is
// proportional to the market index.
const minDiameter = 14;
const maxDiameter = 92;
const sizeScale = maxDiameter / Math.sqrt(indexMax);
function diameterFor(value) {
  return Math.max(minDiameter, sizeScale * Math.sqrt(value));
}

// Painter's order: largest bubbles first, so small ones stay on top.
const orderedData = data.slice().sort((a, b) => b[MARKET_INDEX] - a[MARKET_INDEX]);

// Axis floors come from the data, padded so no bubble spills over an axis line.
const growthValues = data.map((d) => d[GROWTH]).filter((v) => v != null);
const growthMax = Math.max(...growthValues);
const growthMin = Math.min(...growthValues);
const growthPad = (growthMax - growthMin) * 0.1;

const chart = echarts.init(document.getElementById("container"));

// Size legend: three reference bubbles drawn like the data marks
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
    style: { text: MARKET_INDEX, fill: t.inkSoft, fontSize: 16, fontWeight: "bold" },
  },
  ...legendSamples.map((sample) => ({
    type: "circle",
    shape: { cx: legendCx, cy: sample.cy, r: diameterFor(sample.value) / 2 },
    style: { fill: t.palette[0], opacity: 0.68, stroke: t.pageBg, lineWidth: 1.5 },
  })),
  ...legendSamples.map((sample) => ({
    type: "text",
    left: legendCx + maxDiameter / 2 + 14,
    top: sample.cy - 9,
    style: { text: `${Math.round(sample.value)}`, fill: t.inkSoft, fontSize: 16 },
  })),
];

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
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: GROWTH,
    min: Math.floor(growthMin - growthPad),
    max: Math.ceil(growthMax + growthPad / 2),
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "scatter",
      data: orderedData.map((d) => [d[RD_SPEND], d[GROWTH], d[MARKET_INDEX]]),
      symbolSize: (value) => diameterFor(value[2]),
      itemStyle: { color: t.palette[0], opacity: 0.68, borderColor: t.pageBg, borderWidth: 1.5 },
    },
  ],
  graphic: legendGraphics,
});
