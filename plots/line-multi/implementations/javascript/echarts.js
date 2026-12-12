// anyplot.ai
// line-multi: Multi-Line Comparison Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const DAY = "Trading Day"; // role: x
const COMPANIES = ["NovaChip", "Solaris Energy", "Vertex Biotech", "Cascade Retail"]; // role: y
const PRICE_LABEL = "Indexed Price (Day 1 = 100)";

// Data: replace this block with your own records, one object per row
// Indexed closing price (start = 100) over 60 trading days: a random walk with
// drift per company, so the series diverge in both level and trend.
const params = [
  { seed: 11, drift: 0.55, vol: 1.6 },
  { seed: 29, drift: 0.15, vol: 2.0 },
  { seed: 47, drift: -0.25, vol: 2.4 },
  { seed: 63, drift: 0.05, vol: 1.2 },
];
const walks = params.map((c) => {
  const rand = makeLcg(c.seed);
  let price = 100;
  return Array.from({ length: 60 }, (_, i) => {
    if (i > 0) price += c.drift + (rand() - 0.5) * c.vol;
    return +price.toFixed(2);
  });
});
const data = walks[0].map((_, i) => ({
  [DAY]: i + 1,
  ...Object.fromEntries(COMPANIES.map((name, k) => [name, walks[k][i]])),
}));

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);
const baseline = data[0][COMPANIES[0]];
const lineStyles = ["solid", "solid", "dashed", "dotted"];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-multi · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  legend: {
    top: 64,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 26,
    itemHeight: 4,
  },
  grid: { left: 90, right: 130, top: 130, bottom: 80 },
  tooltip: { trigger: "axis" },
  labelLayout: { moveOverlap: "shiftY" },
  xAxis: {
    type: "category",
    data: days,
    name: DAY,
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 9 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: PRICE_LABEL,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: COMPANIES.map((name, i) => ({
    name,
    type: "line",
    data: data.map((d) => d[name] ?? null),
    symbol: "none",
    smooth: false,
    lineStyle: { color: t.palette[i % t.palette.length], width: 3, type: lineStyles[i % lineStyles.length] },
    itemStyle: { color: t.palette[i % t.palette.length] },
    emphasis: { focus: "series" },
    endLabel: {
      show: true,
      formatter: (p) => Number(p.value).toFixed(1),
      color: t.palette[i % t.palette.length],
      fontSize: 14,
      fontWeight: "bold",
      distance: 10,
    },
    markLine:
      i === 0
        ? {
            symbol: "none",
            silent: true,
            animation: false,
            label: {
              show: true,
              formatter: `Day ${days[0]} = ${Math.round(baseline)}`,
              position: "insideEndTop",
              color: t.inkSoft,
              fontSize: 12,
            },
            lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
            data: [{ yAxis: baseline }],
          }
        : undefined,
  })),
});
