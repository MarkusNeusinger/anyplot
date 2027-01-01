// anyplot.ai
// waterfall-basic: Basic Waterfall Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STEP = "Step"; // role: category
const CHANGE = "Amount ($ thousands)"; // role: value

// Data: replace this block with your own records, one object per row.
// First row = start total, last row = end total, rows between = changes.
const data = [
  { [STEP]: "Opening Balance", [CHANGE]: 850 },
  { [STEP]: "Product Sales", [CHANGE]: 320 },
  { [STEP]: "Service Revenue", [CHANGE]: 180 },
  { [STEP]: "Returns & Discounts", [CHANGE]: -95 },
  { [STEP]: "Operating Costs", [CHANGE]: -410 },
  { [STEP]: "Taxes", [CHANGE]: -145 },
  { [STEP]: "Closing Balance", [CHANGE]: 700 },
];

// Plot: reads only data and the constants above
const fmt = (n) => n.toLocaleString("en-US");

const lastIndex = data.length - 1;
const base = [];
const totalSeries = [];
const increaseSeries = [];
const decreaseSeries = [];
const mainText = [];
const runningText = [];
const levels = []; // running total after each bar

let cumulative = 0;
data.forEach((d, i) => {
  const value = d[CHANGE];
  const isTotal = i === 0 || i === lastIndex;
  totalSeries.push(0);
  increaseSeries.push(0);
  decreaseSeries.push(0);

  if (value == null) {
    // A missing value draws no bar and no label; the running total carries on
    base.push(cumulative);
    mainText.push("");
    runningText.push("");
  } else if (isTotal) {
    base.push(0);
    cumulative = value;
    totalSeries[i] = value;
    mainText.push(`$${fmt(value)}k`);
    runningText.push("");
  } else if (value >= 0) {
    base.push(cumulative);
    increaseSeries[i] = value;
    cumulative += value;
    mainText.push(`+$${fmt(value)}k`);
    runningText.push(`Total: $${fmt(cumulative)}k`);
  } else {
    cumulative += value;
    base.push(cumulative);
    decreaseSeries[i] = -value;
    mainText.push(`-$${fmt(Math.abs(value))}k`);
    runningText.push(`Total: $${fmt(cumulative)}k`);
  }
  levels.push(cumulative);
});

const yAxisMax = Math.ceil((Math.max(...levels, ...base) * 1.05) / 300) * 300;

// Connectors: a horizontal segment at each running total, from one bar to the next
const connectors = levels.slice(0, -1).map((level, i) => [{ coord: [i, level] }, { coord: [i + 1, level] }]);

const chart = echarts.init(document.getElementById("container"));

const topLabel = {
  show: true,
  position: "top",
  formatter: (params) => {
    if (params.value === 0) return "";
    const idx = params.dataIndex;
    const sub = runningText[idx];
    return sub ? `{main|${mainText[idx]}}\n{sub|${sub}}` : `{main|${mainText[idx]}}`;
  },
  rich: {
    main: { color: t.inkSoft, fontSize: 16, lineHeight: 18 },
    sub: { color: t.inkSoft, fontSize: 14, lineHeight: 16 },
  },
};

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "waterfall-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 26, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    formatter: (params) => {
      const idx = params[0].dataIndex;
      const sub = runningText[idx];
      return `${data[idx][STEP]}<br/>${mainText[idx]}${sub ? `<br/>${sub}` : ""}`;
    },
  },
  legend: {
    data: ["Total", "Increase", "Decrease"],
    top: 60,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 12,
  },
  grid: { left: 110, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "category",
    data: data.map((d) => d[STEP]),
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: CHANGE,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    max: yAxisMax,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}k" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "placeholder",
      type: "bar",
      stack: "total",
      silent: true,
      itemStyle: { color: "transparent" },
      data: base,
      markLine: {
        silent: true,
        symbol: "none",
        animation: false,
        label: { show: false },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5, opacity: 0.7 },
        data: connectors,
      },
    },
    {
      name: "Total",
      type: "bar",
      stack: "total",
      barWidth: "55%",
      itemStyle: { color: t.palette[2] },
      label: topLabel,
      data: totalSeries,
    },
    {
      name: "Increase",
      type: "bar",
      stack: "total",
      barWidth: "55%",
      itemStyle: { color: t.palette[0] },
      label: topLabel,
      data: increaseSeries,
    },
    {
      name: "Decrease",
      type: "bar",
      stack: "total",
      barWidth: "55%",
      itemStyle: { color: t.palette[4] },
      label: topLabel,
      data: decreaseSeries,
    },
  ],
});
