// anyplot.ai
// indicator-rsi: RSI Technical Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const OVERBOUGHT = 70; // conventional RSI overbought level
const OVERSOLD = 30; // conventional RSI oversold level
const NEUTRAL = 50; // bullish / bearish centerline
const LOOKBACK = 14; // standard RSI period

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const RSI = "RSI"; // role: rsi

// Data: replace this block with your own records, for example rows read from a CSV of dates and RSI values
const data = (() => {
  const lcg = (seed) => {
    let state = seed;
    return () => {
      state = (state * 1664525 + 1013904223) % 4294967296;
      return state / 4294967296;
    };
  };

  const nextTradingDay = (date) => {
    const next = new Date(date);
    do {
      next.setUTCDate(next.getUTCDate() + 1);
    } while (next.getUTCDay() === 0 || next.getUTCDay() === 6);
    return next;
  };

  const wilderRsi = (closes, period) => {
    const rsi = new Array(closes.length).fill(null);
    let avgGain = 0;
    let avgLoss = 0;
    for (let i = 1; i <= period; i += 1) {
      const change = closes[i] - closes[i - 1];
      avgGain += Math.max(change, 0);
      avgLoss += Math.max(-change, 0);
    }
    avgGain /= period;
    avgLoss /= period;
    rsi[period] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
    for (let i = period + 1; i < closes.length; i += 1) {
      const change = closes[i] - closes[i - 1];
      avgGain = (avgGain * (period - 1) + Math.max(change, 0)) / period;
      avgLoss = (avgLoss * (period - 1) + Math.max(-change, 0)) / period;
      rsi[i] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
    }
    return rsi;
  };

  const totalDays = 130;
  const rand = lcg(42);
  const dates = [new Date("2025-01-02T00:00:00Z")];
  for (let i = 1; i < totalDays; i += 1) {
    dates.push(nextTradingDay(dates[i - 1]));
  }
  const closes = [64.2];
  for (let i = 1; i < totalDays; i += 1) {
    const cycle = Math.sin(i / 9) * 0.4;
    const noise = (rand() - 0.5) * 1.7;
    closes.push(Math.max(10, closes[i - 1] + cycle + noise));
  }
  const rsi = wilderRsi(closes, LOOKBACK);
  return dates
    .map((day, i) => ({ [DATE]: day.toISOString(), [RSI]: rsi[i] }))
    .slice(LOOKBACK);
})();

// Plot: reads only data and the constants above
const hexToRgba = (hex, alpha) => {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

const points = data
  .filter((d) => d[DATE] != null && d[RSI] != null)
  .map((d) => [new Date(d[DATE]).getTime(), d[RSI]]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  color: [t.palette[0]],
  title: {
    text: "indicator-rsi · javascript · echarts · anyplot.ai",
    subtext: `${LOOKBACK}-period ${RSI} on daily closing prices · overbought > ${OVERBOUGHT} · oversold < ${OVERSOLD}`,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 90, right: 150, top: 140, bottom: 90 },
  xAxis: {
    type: "time",
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    interval: 10,
    name: RSI,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      name: `${RSI} (${LOOKBACK})`,
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      data: points,
      markArea: {
        silent: true,
        data: [
          [{ yAxis: OVERBOUGHT, itemStyle: { color: hexToRgba(t.palette[4], 0.1) } }, { yAxis: 100 }],
          [{ yAxis: 0, itemStyle: { color: hexToRgba(t.inkSoft, 0.12) } }, { yAxis: OVERSOLD }],
        ],
      },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5 },
        label: { color: t.inkSoft, fontSize: 14, formatter: "{b}", position: "end" },
        data: [
          { yAxis: OVERBOUGHT, name: "Overbought" },
          { yAxis: NEUTRAL, name: "Neutral", lineStyle: { type: "dotted" } },
          { yAxis: OVERSOLD, name: "Oversold" },
        ],
      },
    },
  ],
});
