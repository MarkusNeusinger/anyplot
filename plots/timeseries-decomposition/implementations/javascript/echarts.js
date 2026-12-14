// anyplot.ai
// timeseries-decomposition: Time Series Decomposition Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Constants
const PERIOD = 12; // seasonal cycle length in observations (monthly data)

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const VALUE = "Revenue (USD)"; // role: value

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, regular spacing, at least two full seasonal cycles)
const data = (() => {
  // 10 years of monthly e-commerce revenue: linear growth + holiday seasonality + noise
  const seasonalTrue = [-4000, -3500, -1500, -500, 500, 1000, 500, -500, 0, 1500, 3500, 4500];
  let lcgSeed = 42;
  const nextRandom = () => {
    lcgSeed = (lcgSeed * 1103515245 + 12345) & 0x7fffffff;
    return lcgSeed / 0x7fffffff;
  };
  return Array.from({ length: 120 }, (_, idx) => {
    const month = String((idx % 12) + 1).padStart(2, "0");
    const noise = (nextRandom() - 0.5) * 3000;
    return {
      [DATE]: `${2014 + Math.floor(idx / 12)}-${month}-01`,
      [VALUE]: Math.round(28000 + 280 * idx + seasonalTrue[idx % 12] + noise),
    };
  });
})();

// Plot: reads only data and the constants above
const n = data.length;
const half = PERIOD / 2;
const dateLabels = data.map((d) => d[DATE].slice(0, 7));
const revenue = data.map((d) => d[VALUE]);

// Classical additive decomposition: centered moving average, seasonal index, residual
const trendRaw = new Array(n).fill(null);
for (let idx = half; idx < n - half; idx++) {
  let sum = 0.5 * revenue[idx - half] + 0.5 * revenue[idx + half];
  for (let k = idx - half + 1; k <= idx + half - 1; k++) sum += revenue[k];
  trendRaw[idx] = sum / PERIOD;
}
const seasonalSums = new Array(PERIOD).fill(0);
const seasonalCounts = new Array(PERIOD).fill(0);
trendRaw.forEach((tr, idx) => {
  if (tr !== null) {
    seasonalSums[idx % PERIOD] += revenue[idx] - tr;
    seasonalCounts[idx % PERIOD] += 1;
  }
});
const seasonalRaw = seasonalSums.map((s, m) => s / seasonalCounts[m]);
const seasonalMean = seasonalRaw.reduce((a, b) => a + b, 0) / PERIOD;
const seasonalIndex = seasonalRaw.map((s) => s - seasonalMean);

const trendData = trendRaw.map((v) => (v === null ? null : Math.round(v)));
const seasonalData = dateLabels.map((_, idx) => Math.round(seasonalIndex[idx % PERIOD]));
const residualData = revenue.map((v, idx) =>
  trendRaw[idx] === null ? null : Math.round(v - trendRaw[idx] - seasonalIndex[idx % PERIOD])
);

// Callout targets: strongest seasonal month, largest absolute residual
const seasonalPeakIdx = seasonalData.indexOf(Math.max(...seasonalData));
let residualPeakIdx = 0;
let residualPeakAbs = -Infinity;
residualData.forEach((v, idx) => {
  if (v !== null && Math.abs(v) > residualPeakAbs) {
    residualPeakAbs = Math.abs(v);
    residualPeakIdx = idx;
  }
});

const dollarFormatter = (v) => (v < 0 ? "-$" : "$") + Math.abs(v).toLocaleString("en-US");
const markLabel = (text) => ({
  show: true,
  position: "top",
  color: t.ink,
  fontSize: 12,
  fontWeight: 600,
  formatter: text,
});

const panels = [
  { name: "Original", yName: VALUE, values: revenue, width: 3 },
  { name: "Trend", yName: VALUE, values: trendData, width: 3 },
  { name: "Seasonal", yName: "Deviation (USD)", values: seasonalData, width: 3 },
  { name: "Residual", yName: "Residual (USD)", values: residualData, width: 2 },
];
const PANEL_TOP = 94;
const PANEL_STEP = 204;
const PANEL_HEIGHT = 160;

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  tooltip: { trigger: "axis" },
  axisPointer: { link: [{ xAxisIndex: "all" }] },
  title: [
    {
      text: "timeseries-decomposition · javascript · echarts · anyplot.ai",
      left: "center",
      top: 20,
      textStyle: { color: t.ink, fontSize: 22 },
    },
    ...panels.map((p, i) => ({
      text: p.name,
      left: 116,
      top: PANEL_TOP - 24 + i * PANEL_STEP,
      textStyle: { color: t.ink, fontSize: 16, fontWeight: 600 },
    })),
  ],
  grid: panels.map((_, i) => ({ left: 116, right: 50, top: PANEL_TOP + i * PANEL_STEP, height: PANEL_HEIGHT })),
  xAxis: panels.map((_, i) => {
    const bottom = i === panels.length - 1;
    return {
      type: "category",
      gridIndex: i,
      data: dateLabels,
      boundaryGap: false,
      axisLine: { show: bottom, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      axisLabel: {
        show: bottom,
        color: t.inkSoft,
        fontSize: 14,
        formatter: (value) => (value.endsWith("-01") ? value.slice(0, 4) : ""),
      },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    };
  }),
  yAxis: panels.map((p, i) => ({
    type: "value",
    gridIndex: i,
    scale: true,
    name: p.yName,
    nameLocation: "middle",
    nameGap: 46,
    nameRotate: 90,
    nameTextStyle: { color: t.inkSoft, fontSize: 13 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: dollarFormatter },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  })),
  series: panels.map((p, i) => {
    const series = {
      name: p.name,
      type: "line",
      xAxisIndex: i,
      yAxisIndex: i,
      data: p.values,
      connectNulls: false,
      symbol: "none",
      lineStyle: { width: p.width, color: t.palette[i] },
      itemStyle: { color: t.palette[i] },
    };
    const target = p.name === "Seasonal" ? seasonalPeakIdx : p.name === "Residual" ? residualPeakIdx : null;
    if (target !== null) {
      series.markPoint = {
        symbolSize: 10,
        itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
        label: markLabel(p.name === "Seasonal" ? "Peak season" : "Largest outlier"),
        data: [{ coord: [dateLabels[target], p.values[target]] }],
      };
    }
    if (p.name === "Residual") {
      series.markLine = {
        symbol: "none",
        silent: true,
        label: { show: false },
        lineStyle: { color: t.ink, type: "dashed", width: 1 },
        data: [{ yAxis: 0 }],
      };
    }
    return series;
  }),
});
