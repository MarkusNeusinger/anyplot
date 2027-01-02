// anyplot.ai
// probability-weibull: Weibull Probability Plot for Reliability Analysis
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time to Failure (hours)";  // role: time_to_failure
const CENSORED = "Censored";  // role: is_censored

// Data: hydraulic pump service-life study (hours, n=20), sorted ascending by time
// 14 failures, 6 right-censored (still running at inspection end)
const data = [
  { [TIME]: 620, [CENSORED]: false },
  { [TIME]: 890, [CENSORED]: false },
  { [TIME]: 1100, [CENSORED]: true },
  { [TIME]: 1340, [CENSORED]: false },
  { [TIME]: 1580, [CENSORED]: false },
  { [TIME]: 1920, [CENSORED]: true },
  { [TIME]: 2200, [CENSORED]: false },
  { [TIME]: 2550, [CENSORED]: false },
  { [TIME]: 2900, [CENSORED]: true },
  { [TIME]: 3300, [CENSORED]: false },
  { [TIME]: 3750, [CENSORED]: false },
  { [TIME]: 4100, [CENSORED]: false },
  { [TIME]: 4600, [CENSORED]: true },
  { [TIME]: 5200, [CENSORED]: false },
  { [TIME]: 5900, [CENSORED]: false },
  { [TIME]: 6700, [CENSORED]: false },
  { [TIME]: 7800, [CENSORED]: true },
  { [TIME]: 9200, [CENSORED]: false },
  { [TIME]: 11000, [CENSORED]: false },
  { [TIME]: 13500, [CENSORED]: true },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[TIME] != null)
  .sort((a, b) => a[TIME] - b[TIME]);
const n = rows.length;

// Johnson's adjusted rank for the failures (suspensions get no rank), then the
// median rank (rank - 0.3) / (n + 0.4), n counting all units
const failurePoints = [];
const censoredTimes = [];
let prevRank = 0;
rows.forEach((d, idx) => {
  if (d[CENSORED]) {
    censoredTimes.push(d[TIME]);
  } else {
    prevRank += (n + 1 - prevRank) / (1 + (n - idx));
    const F = (prevRank - 0.3) / (n + 0.4);
    failurePoints.push({ time: d[TIME], yW: Math.log(-Math.log(1 - F)) });
  }
});

// Linear regression: ln(time) vs Weibull y gives beta (shape) and eta (scale)
const logT = failurePoints.map((p) => Math.log(p.time));
const yVals = failurePoints.map((p) => p.yW);
const nF = failurePoints.length;
const mLogT = logT.reduce((a, b) => a + b, 0) / nF;
const mY = yVals.reduce((a, b) => a + b, 0) / nF;
let ssXX = 0, ssXY = 0;
for (let i = 0; i < nF; i++) {
  ssXX += (logT[i] - mLogT) ** 2;
  ssXY += (logT[i] - mLogT) * (yVals[i] - mY);
}
const beta = ssXY / ssXX;
const intercept = mY - beta * mLogT;
const eta = Math.exp(-intercept / beta);

// Axis limits from the data
const times = rows.map((d) => d[TIME]);
const tMin = Math.round(Math.min(...times) * 0.565);
const tMax = Math.round(Math.max(...times) * 1.63);
const timeTicks = [500, 1000, 2000, 5000, 10000, 20000];
const yMin = Math.min(...yVals) - 1.15;
const yMax = Math.max(...yVals) + 1.09;

const fitData = [
  [tMin, beta * Math.log(tMin) + intercept],
  [tMax, beta * Math.log(tMax) + intercept],
];

// Round probabilities for the axis ticks, placed at their Weibull-scale position
const tickProbs = [0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.632, 0.8, 0.9, 0.95, 0.99];
const tickYs = tickProbs
  .map((p) => ({ p, y: Math.log(-Math.log(1 - p)) }))
  .filter((q) => q.y > yMin + 0.1 && q.y < yMax - 0.1);
const probOf = (val) => (1 - Math.exp(-Math.exp(val))) * 100;

// Censored markers sit on the fitted line at their suspension time
const censoredData = censoredTimes.map((time) => [time, beta * Math.log(time) + intercept]);

const betaStr = beta.toFixed(2);
const etaStr = Math.round(eta).toLocaleString("en-US");

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "probability-weibull · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) =>
      `${p.seriesName}<br/>${Math.round(p.value[0]).toLocaleString("en-US")} h · ${probOf(p.value[1]).toFixed(1)}%`,
  },

  legend: {
    top: 65,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 32,
    data: [
      { name: "Failure", icon: "circle" },
      { name: "Censored (suspended)", icon: "circle" },
      { name: "Weibull Fit", icon: "roundRect" },
      { name: "63.2% Reference", icon: "roundRect" },
    ],
  },

  grid: { left: 115, right: 70, top: 110, bottom: 90 },

  xAxis: {
    type: "log",
    name: TIME,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: tMin,
    max: tMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      customValues: timeTicks,
      formatter: (val) => (val >= 1000 ? (val / 1000).toFixed(0) + "k" : String(val)),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { customValues: timeTicks },
    splitLine: { lineStyle: { color: t.grid, type: "dashed" }, customValues: timeTicks },
    minorSplitLine: { show: false },
    minorTick: { show: false },
  },

  yAxis: {
    type: "value",
    name: "Cumulative Failure Probability",
    nameLocation: "middle",
    nameGap: 88,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: yMin,
    max: yMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      customValues: tickYs.map((q) => q.y),
      // Convert the Weibull y-value back to a probability percentage
      formatter: (val) => {
        const pct = probOf(val);
        return (Math.abs(pct - 63.2) < 0.1 ? pct.toFixed(1) : String(Math.round(pct))) + "%";
      },
    },
    axisTick: { customValues: tickYs.map((q) => q.y) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid }, customValues: tickYs.map((q) => q.y) },
  },

  series: [
    {
      name: "Weibull Fit",
      type: "line",
      data: fitData,
      symbol: "none",
      lineStyle: { color: t.palette[2], width: 3 },
      itemStyle: { color: t.palette[2] },
      z: 2,
    },
    // Horizontal reference at 63.2% cumulative probability (y = 0)
    {
      name: "63.2% Reference",
      type: "line",
      data: [[tMin, 0], [tMax, 0]],
      symbol: "none",
      lineStyle: { color: t.palette[3], width: 2, type: "dashed" },
      itemStyle: { color: t.palette[3] },
      z: 1,
    },
    {
      name: "Failure",
      type: "scatter",
      data: failurePoints.map((p) => [p.time, p.yW]),
      symbolSize: 16,
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 1.5 },
      z: 3,
    },
    {
      name: "Censored (suspended)",
      type: "scatter",
      data: censoredData,
      symbolSize: 16,
      itemStyle: { color: "transparent", borderColor: t.inkSoft, borderWidth: 2 },
      z: 3,
    },
  ],

  // Weibull parameter annotation
  graphic: [
    {
      type: "group",
      left: "40%",
      top: "18%",
      children: [
        {
          type: "rect",
          shape: { width: 200, height: 66, r: 4 },
          style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1 },
        },
        {
          type: "text",
          style: { text: `β (shape)  =  ${betaStr}`, fill: t.ink, fontSize: 15, fontWeight: "bold", x: 14, y: 14 },
        },
        {
          type: "text",
          style: { text: `η (char. life)  =  ${etaStr} h`, fill: t.ink, fontSize: 15, fontWeight: "bold", x: 14, y: 38 },
        },
      ],
    },
  ],
});
