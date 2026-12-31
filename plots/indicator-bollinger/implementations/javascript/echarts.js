// anyplot.ai
// indicator-bollinger: Bollinger Bands Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close"; // role: close
const SMA = "SMA (20)"; // role: sma
const UPPER = "Upper Band"; // role: upper_band
const LOWER = "Lower Band"; // role: lower_band

// Data: replace this block with your own records, one object per row.
// Aurora Biotech (ABTX) daily close over 120 trading days (fixed-seed LCG)
// with a 20-period SMA and +-2 standard-deviation bands.
const data = (() => {
  const PERIOD = 20;
  const NUM_STD_DEV = 2;
  let state = 20240102;
  const rand = () => {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const days = [];
  const closes = [];
  let cursor = new Date(Date.UTC(2024, 0, 2));
  let price = 84;
  while (days.length < 120) {
    const weekday = cursor.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      price += gaussian() * 1.1 + 0.05;
      days.push(cursor.toISOString().slice(0, 10));
      closes.push(Math.max(price, 5));
    }
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return days.map((day, i) => {
    const row = { [DATE]: day, [CLOSE]: closes[i], [SMA]: null, [UPPER]: null, [LOWER]: null };
    if (i >= PERIOD - 1) {
      const window = closes.slice(i - PERIOD + 1, i + 1);
      const mean = window.reduce((sum, v) => sum + v, 0) / PERIOD;
      const stdDev = Math.sqrt(window.reduce((sum, v) => sum + (v - mean) ** 2, 0) / PERIOD);
      row[SMA] = mean;
      row[UPPER] = mean + NUM_STD_DEV * stdDev;
      row[LOWER] = mean - NUM_STD_DEV * stdDev;
    }
    return row;
  });
})();

// Plot: reads only data and the constants above
const MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const NUM_DAYS = data.length;
const dates = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTH_NAMES[day.getUTCMonth()]} ${day.getUTCDate()}`;
});
const fullDates = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTH_NAMES[day.getUTCMonth()]} ${day.getUTCDate()}, ${day.getUTCFullYear()}`;
});
const closes = data.map((d) => d[CLOSE]);
const sma = data.map((d) => d[SMA]);
const upperBand = data.map((d) => d[UPPER]);
const lowerBand = data.map((d) => d[LOWER]);
const bandSpread = data.map((d) => (d[UPPER] == null || d[LOWER] == null ? null : d[UPPER] - d[LOWER]));

const bandColor = t.palette[1];

// Y-axis auto-scale: pad a few dollars beyond the close/band extremes so the
// squeeze/expansion pattern fills the canvas instead of sitting in a $0-$100 strip.
const spanValues = [];
for (let i = 0; i < NUM_DAYS; i += 1) {
  spanValues.push(closes[i]);
  if (upperBand[i] !== null) spanValues.push(upperBand[i]);
  if (lowerBand[i] !== null) spanValues.push(lowerBand[i]);
}
const dataMin = Math.min(...spanValues);
const dataMax = Math.max(...spanValues);
const yPad = (dataMax - dataMin) * 0.1;
const yMin = Math.floor(dataMin - yPad);
const yMax = Math.ceil(dataMax + yPad);

// Locate the tightest squeeze (minimum band spread) to annotate the key
// Bollinger pattern instead of leaving the story purely implicit in color.
// Every day that has both bands is a candidate.
let squeezeIndex = -1;
let minSpread = Infinity;
for (let i = 0; i < NUM_DAYS; i += 1) {
  if (bandSpread[i] !== null && bandSpread[i] < minSpread) {
    minSpread = bandSpread[i];
    squeezeIndex = i;
  }
}

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -------------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "indicator-bollinger · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [CLOSE, SMA, UPPER, LOWER],
    top: 60,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 90, right: 60, top: 140, bottom: 80 },
  tooltip: {
    trigger: "axis",
    formatter: (params) =>
      [
        fullDates[params[0].dataIndex],
        ...params
          .filter((p) => !p.seriesName.includes("band fill"))
          .map((p) => `${p.marker} ${p.seriesName}: $${p.value == null ? "-" : p.value.toFixed(2)}`),
      ].join("<br/>"),
  },
  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 9 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Price (USD)",
    nameTextStyle: { color: t.ink, fontSize: 14 },
    min: yMin,
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: `${LOWER} (band fill)`,
      type: "line",
      data: lowerBand,
      stack: "band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      z: 1,
    },
    {
      name: "Band Spread (band fill)",
      type: "line",
      data: bandSpread,
      stack: "band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: bandColor, opacity: 0.15 },
      z: 1,
    },
    {
      name: UPPER,
      type: "line",
      data: upperBand,
      symbol: "none",
      itemStyle: { color: bandColor },
      lineStyle: {
        color: bandColor,
        width: 1.5,
        type: "dashed",
        opacity: 0.75,
      },
      z: 2,
    },
    {
      name: LOWER,
      type: "line",
      data: lowerBand,
      symbol: "none",
      itemStyle: { color: bandColor },
      lineStyle: {
        color: bandColor,
        width: 1.5,
        type: "dashed",
        opacity: 0.75,
      },
      z: 2,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1 },
        label: {
          formatter: "Tightest squeeze",
          color: t.inkSoft,
          fontSize: 12,
          position: "insideEndTop",
        },
        data: squeezeIndex >= 0 ? [{ xAxis: dates[squeezeIndex] }] : [],
      },
    },
    {
      name: SMA,
      type: "line",
      data: sma,
      symbol: "none",
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: 2, type: "dotted" },
      z: 3,
    },
    {
      name: CLOSE,
      type: "line",
      data: closes,
      symbol: "none",
      itemStyle: { color: t.palette[0] },
      lineStyle: { color: t.palette[0], width: 3 },
      z: 4,
    },
  ],
});
