// anyplot.ai
// histogram-returns-distribution: Returns Distribution Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width: W, height: H } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const RETURNS = "Daily return (%)"; // role: returns

// Data: replace this block with your own records, one object per row
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// one trading year: weekdays from 2024-01-01, as ISO date strings
const tradingDays = Array.from({ length: 400 }, (_, day) => new Date(Date.UTC(2024, 0, 1 + day)))
  .filter((when) => when.getUTCDay() !== 0 && when.getUTCDay() !== 6)
  .slice(0, 252);
const data = tradingDays.map((when) => {
  let r = 0.0004 + 0.011 * randNormal(); // ~0.04% mean, 1.1% daily std
  if (rand() < 0.06) {
    // occasional volatility-cluster shock, skewed toward downside (crash risk)
    const sign = rand() < 0.65 ? -1 : 1;
    r += sign * (0.02 + 0.025 * rand());
  }
  return { [DATE]: when.toISOString().slice(0, 10), [RETURNS]: r * 100 };
});

// Plot: reads only data and the constants above
const returns = data.map((d) => d[RETURNS]).filter((v) => v != null);
const n = returns.length;

// --- Statistics ---------------------------------------------------------------
const mean = returns.reduce((a, r) => a + r, 0) / n;
const variance = returns.reduce((a, r) => a + (r - mean) ** 2, 0) / n;
const std = Math.sqrt(variance);
const skewness = returns.reduce((a, r) => a + ((r - mean) / std) ** 3, 0) / n;
const kurtosis =
  returns.reduce((a, r) => a + ((r - mean) / std) ** 4, 0) / n - 3;

function normalPdf(x) {
  return (
    (1 / (std * Math.sqrt(2 * Math.PI))) *
    Math.exp(-0.5 * ((x - mean) / std) ** 2)
  );
}

// --- Histogram binning (density-normalized) ----------------------------------
const binCount = 25;
const min = Math.min(...returns);
const max = Math.max(...returns);
const binWidth = (max - min) / binCount;

const counts = new Array(binCount).fill(0);
for (const r of returns) {
  const idx = Math.min(binCount - 1, Math.floor((r - min) / binWidth));
  counts[idx]++;
}

const binCenters = counts.map((_, i) => min + (i + 0.5) * binWidth);
const densities = counts.map((c) => c / (n * binWidth));
const curveSteps = 120;
const normalCurve = Array.from({ length: curveSteps + 1 }, (_, i) => {
  const x = min + (i / curveSteps) * (max - min);
  return [x, normalPdf(x)];
});

const tailLo = mean - 2 * std;
const tailHi = mean + 2 * std;
// one record per bin: [left edge, right edge, density], colored by tail membership
const barData = binCenters.map((x, i) => ({
  value: [min + i * binWidth, min + (i + 1) * binWidth, densities[i]],
  itemStyle: { color: x < tailLo || x > tailHi ? t.amber : t.palette[0] },
}));

// --- Title (fontsize scales with title length, 67-char baseline) ------------
const titleText =
  "Equity ETF Daily Returns · histogram-returns-distribution · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

// --- Stats box (spec explicitly requires a stats text box) ------------------
const boxW = 380;
const boxH = 220;
const boxX = W - 60 - boxW;
const boxY = 160;
const statLines = [
  `Observations: ${n}`,
  `Mean: ${mean.toFixed(3)}%`,
  `Std dev: ${std.toFixed(3)}%`,
  `Skewness: ${skewness.toFixed(2)}`,
  `Kurtosis: ${kurtosis.toFixed(2)}`,
];

// two decimals, or three significant digits for very small values
const fmt = (v) => (Math.abs(v) >= 0.1 || v === 0 ? v.toFixed(2) : Number(v.toPrecision(3)).toString());

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize },
  },
  legend: {
    top: 66,
    left: "center",
    data: ["Daily returns", "Normal fit"],
    itemWidth: 24,
    itemHeight: 14,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      const v = p.value;
      if (p.seriesName === "Daily returns") {
        return `Daily returns<br/>Bin: ${fmt(v[0])} % to ${fmt(v[1])} %<br/>Density: ${fmt(v[2])} per %<br/>Days: ${Math.round(v[2] * n * binWidth)}`;
      }
      return `Normal fit<br/>${RETURNS}: ${fmt(v[0])} %<br/>Density: ${fmt(v[1])} per %`;
    },
  },
  grid: { left: 100, right: 60, top: 150, bottom: 110 },
  xAxis: {
    type: "value",
    name: RETURNS,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value} %" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Density",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Daily returns",
      type: "custom",
      data: barData,
      encode: { x: [0, 1], y: 2 },
      itemStyle: { color: t.palette[0] },
      renderItem: (params, api) => {
        const topLeft = api.coord([api.value(0), api.value(2)]);
        const bottomRight = api.coord([api.value(1), 0]);
        return {
          type: "rect",
          shape: {
            x: topLeft[0],
            y: topLeft[1],
            width: bottomRight[0] - topLeft[0],
            height: bottomRight[1] - topLeft[1],
          },
          style: api.style({ stroke: t.pageBg, lineWidth: 1 }),
        };
      },
      z: 2,
    },
    {
      name: "Normal fit",
      type: "line",
      data: normalCurve,
      symbol: "none",
      lineStyle: { width: 3, color: t.palette[1] },
      itemStyle: { color: t.palette[1] },
      z: 3,
    },
  ],
  graphic: [
    {
      type: "rect",
      z: 100,
      left: boxX,
      top: boxY,
      shape: { width: boxW, height: boxH, r: 10 },
      style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1 },
    },
    {
      type: "text",
      z: 101,
      left: boxX + 24,
      top: boxY + 20,
      style: { text: "Statistics", fill: t.ink, fontSize: 17, fontWeight: "bold" },
    },
    ...statLines.map((line, i) => ({
      type: "text",
      z: 101,
      left: boxX + 24,
      top: boxY + 54 + i * 26,
      style: { text: line, fill: t.inkSoft, fontSize: 15 },
    })),
    {
      type: "rect",
      z: 101,
      left: boxX + 24,
      top: boxY + boxH - 30,
      shape: { width: 16, height: 16, r: 3 },
      style: { fill: t.amber },
    },
    {
      type: "text",
      z: 101,
      left: boxX + 48,
      top: boxY + boxH - 29,
      style: { text: "Tail region (|z| > 2)", fill: t.inkSoft, fontSize: 14 },
    },
  ],
});
