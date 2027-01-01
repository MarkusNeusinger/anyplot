// anyplot.ai
// line-confidence: Line Plot with Confidence Interval
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names.
// The two bound columns are the 95% limits of the prediction interval.
const DAY = "Date";  // role: x
const PREDICTED = "Predicted Active Users";  // role: y
const LOWER = "Lower Bound";  // role: y_lower
const UPPER = "Upper Bound";  // role: y_upper

// Data
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}
const rand = lcg(42);

// Forecast model: trend + weekly seasonality + noise. Uncertainty is tight
// over the observed window (days 0-29) and widens across the forecast
// horizon (days 30-59), matching how prediction intervals grow with lead time.
const data = Array.from({ length: 60 }, (_, i) => {
  const value = 4200 + i * 18 + Math.sin((i / 7) * Math.PI * 2) * 220 + (rand() - 0.5) * 150;
  const margin = 180 * (i < 30 ? 1 : 1 + (i - 30) * 0.06);
  return {
    [DAY]: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10),
    [PREDICTED]: Math.round(value),
    [LOWER]: Math.round(value - margin),
    [UPPER]: Math.round(value + margin),
  };
});

// Plot
const BAND = "95% Prediction Interval";
const dates = data.map((d) =>
  new Date(d[DAY]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }),
);
const predicted = data.map((d) => d[PREDICTED]);
const lower = data.map((d) => d[LOWER]);
const band = data.map((d) => d[UPPER] - d[LOWER]);

// Zoom the y-axis to the data range (rather than starting at 0) so the trend
// and the widening confidence band aren't diluted by empty vertical space.
const yMin = Math.floor((Math.min(...lower) - 100) / 200) * 200;

// The forecast horizon is the second half of the series; marked on the chart
// so viewers can see where the forecast begins.
const forecastStart = Math.floor(data.length / 2);

const chart = echarts.init(document.getElementById("container"));

const title = "Daily Active Users Forecast · line-confidence · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: title,
    left: "center",
    textStyle: { color: t.ink, fontSize: 18, fontWeight: 500 },
  },
  legend: {
    data: [
      { name: PREDICTED, icon: "path://M0,4 L40,4 L40,8 L0,8 Z" },
      { name: BAND, icon: "roundRect" },
    ],
    top: 56,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 100, right: 60, top: 130, bottom: 90 },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const shown = params.filter((p) => p.seriesName !== LOWER);
      const lines = shown.map((p) => {
        const row = data[p.dataIndex];
        const text =
          p.seriesName === BAND
            ? `${row[LOWER].toLocaleString("en-US")} – ${row[UPPER].toLocaleString("en-US")}`
            : p.value.toLocaleString("en-US");
        return `${p.marker} ${p.seriesName}: ${text}`;
      });
      return `${params[0].axisValueLabel}<br/>${lines.join("<br/>")}`;
    },
  },
  xAxis: {
    type: "category",
    data: dates,
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 4 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Daily Active Users",
    min: yMin,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: LOWER,
      type: "line",
      data: lower,
      stack: "confidence-band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      silent: true,
      tooltip: { show: false },
    },
    {
      name: BAND,
      type: "line",
      data: band,
      stack: "confidence-band",
      symbol: "none",
      lineStyle: { opacity: 0 },
      itemStyle: { color: t.palette[0], opacity: 0.25 },
      areaStyle: { color: t.palette[0], opacity: 0.25 },
    },
    {
      name: PREDICTED,
      type: "line",
      data: predicted,
      symbol: "none",
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      z: 3,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5 },
        label: { formatter: "Forecast begins", color: t.inkSoft, fontSize: 13, position: "insideEndTop" },
        data: [{ xAxis: forecastStart }],
      },
    },
  ],
});
