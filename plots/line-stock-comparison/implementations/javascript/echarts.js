// anyplot.ai
// line-stock-comparison: Stock Price Comparison Chart
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Constants
const BASE = 100; // every series is rebased to this value on its first date

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const SYMBOL = "Symbol"; // role: symbol
const PRICE = "Price (USD)"; // role: price

// Data: replace this block with your own records, one object per row
// Fictional tickers (the last one a fictional broad-market index fund), so no real company is shown with invented returns
const symbols = ["NVLA", "ORBX", "KITE", "BMKT"];
const dailyDrifts = [0.00055, 0.00035, 0.0004, 0.00025];
const dailyVolatilities = [0.016, 0.019, 0.014, 0.009];
// Tiny LCG: the browser has no seeded Math.random, so this stands in for it.
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const startDate = new Date("2024-01-02T00:00:00Z");
const dates = [];
for (let offset = 0; dates.length < 252; offset++) {
  const date = new Date(startDate.getTime() + offset * 86400000);
  const weekday = date.getUTCDay();
  if (weekday !== 0 && weekday !== 6) dates.push(date.toISOString());
}
const data = symbols.flatMap((symbol, s) => {
  let price = 100;
  return dates.map((date, i) => {
    if (i > 0) price *= 1 + dailyDrifts[s] + (lcg() - 0.5) * 2 * dailyVolatilities[s];
    return { [DATE]: date, [SYMBOL]: symbol, [PRICE]: price };
  });
});

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[SYMBOL]))];

// Rebase each series to BASE at its first date: price / first_price * BASE.
const stockSeries = groups.map((symbol) => {
  const rows = data
    .filter((d) => d[SYMBOL] === symbol && d[DATE] != null && d[PRICE] != null)
    .sort((a, b) => new Date(a[DATE]) - new Date(b[DATE]));
  const firstPrice = rows[0][PRICE];
  return {
    symbol,
    points: rows.map((d) => [new Date(d[DATE]).getTime(), (d[PRICE] / firstPrice) * BASE]),
  };
});

// Tight y-axis bounds so the rebased band (clustered near BASE) fills the
// canvas instead of an echarts value axis forcing a 0 baseline.
const allValues = stockSeries.flatMap((s) => s.points.map(([, value]) => value));
const valueRange = Math.max(...allValues) - Math.min(...allValues);
const yPadding = valueRange * 0.12;
const yMin = Math.floor((Math.min(...allValues) - yPadding) / 5) * 5;
const yMax = Math.ceil((Math.max(...allValues) + yPadding) / 5) * 5;

// Identify the winner/laggard so the chart can tell that story directly
// instead of leaving it to be read off the legend.
const finalValues = stockSeries.map((s) => s.points[s.points.length - 1][1]);
const bestIndex = finalValues.indexOf(Math.max(...finalValues));
const worstIndex = finalValues.indexOf(Math.min(...finalValues));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-stock-comparison · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 66,
    data: groups,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const day = new Date(params[0].value[0]).toISOString().slice(0, 10);
      const rows = params.map(
        (p) => `${p.marker} ${p.seriesName}: ${p.value[1].toFixed(2)} (index, start = ${BASE})`,
      );
      return [day, ...rows].join("<br/>");
    },
  },
  grid: { left: 110, right: 130, top: 140, bottom: 80 },
  xAxis: {
    type: "time",
    name: DATE,
    nameLocation: "middle",
    nameGap: 32,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yMin,
    max: yMax,
    name: `Performance index (start = ${BASE})`,
    nameLocation: "middle",
    nameGap: 60,
    nameRotate: 90,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: stockSeries.map((s, i) => {
    const isEmphasis = i === bestIndex || i === worstIndex;
    const pctChange = s.points[s.points.length - 1][1] - BASE;
    const sign = pctChange >= 0 ? "+" : "";
    return {
      name: s.symbol,
      type: "line",
      data: s.points,
      showSymbol: false,
      z: isEmphasis ? 3 : 2,
      lineStyle: { width: isEmphasis ? 3.5 : 2.5, opacity: 0.88 },
      endLabel: {
        show: isEmphasis,
        formatter: () => `${s.symbol} ${sign}${pctChange.toFixed(0)}%`,
        color: t.palette[i % t.palette.length],
        fontSize: 13,
        fontWeight: 600,
        distance: 10,
      },
      ...(i === 0
        ? {
            markLine: {
              symbol: "none",
              silent: true,
              lineStyle: { color: t.ink, type: "dashed", width: 1.5 },
              label: { show: false },
              data: [{ yAxis: BASE }],
            },
          }
        : {}),
    };
  }),
});
