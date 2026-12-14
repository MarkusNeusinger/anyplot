// anyplot.ai
// drawdown-basic: Drawdown Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const PRICE = "Portfolio value (USD)"; // role: price

// Tiny fixed-seed LCG: the browser has no seeded RNG.
let seed = 20260824;
function lcgRandom() {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
}
function gaussian() {
  const u1 = lcgRandom() || 1e-6;
  const u2 = lcgRandom();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Data: replace this block with your own records, one object per row
let nav = 100000;
const data = Array.from({ length: 756 }, (_, i) => {
  nav *= 1 + 0.00035 + gaussian() * 0.011;
  return {
    [DATE]: new Date(Date.UTC(2023, 0, 3) + i * 24 * 3600 * 1000).toISOString().slice(0, 10),
    [PRICE]: nav,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[PRICE] != null);
const dates = rows.map((d) => new Date(d[DATE]).getTime());
const navValues = rows.map((d) => d[PRICE]);

// Drawdown as % decline from running maximum.
const drawdownPoints = [];
const recoveryPoints = [];
let runningMax = navValues[0];
let runningMaxIndex = 0;
let maxDrawdown = 0;
let maxDrawdownIndex = 0;
let maxDrawdownPeakIndex = 0;
let inDrawdown = false;
for (let i = 0; i < navValues.length; i += 1) {
  if (navValues[i] >= runningMax) {
    if (inDrawdown) {
      recoveryPoints.push([dates[i], 0]);
      inDrawdown = false;
    }
    runningMax = navValues[i];
    runningMaxIndex = i;
  } else {
    inDrawdown = true;
  }
  const drawdown = ((navValues[i] - runningMax) / runningMax) * 100;
  drawdownPoints.push([dates[i], drawdown]);
  if (drawdown < maxDrawdown) {
    maxDrawdown = drawdown;
    maxDrawdownIndex = i;
    maxDrawdownPeakIndex = runningMaxIndex;
  }
}

// Duration/recovery stats for the deepest drawdown episode.
let maxDrawdownRecoveryIndex = null;
for (let i = maxDrawdownIndex + 1; i < navValues.length; i += 1) {
  if (drawdownPoints[i][1] === 0) {
    maxDrawdownRecoveryIndex = i;
    break;
  }
}
const maxDrawdownDurationDays = maxDrawdownIndex - maxDrawdownPeakIndex;
const recoveryLabel =
  maxDrawdownRecoveryIndex !== null
    ? `Recovery: ${maxDrawdownRecoveryIndex - maxDrawdownIndex}d`
    : "Recovery: not yet recovered";

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "drawdown-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "25px", fontWeight: "600" },
  },
  subtitle: {
    text: `Max drawdown ${maxDrawdown.toFixed(1)}% on ${new Date(dates[maxDrawdownIndex]).toISOString().slice(0, 10)} · Duration: ${maxDrawdownDurationDays}d · ${recoveryLabel}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    labels: { format: "{value:%b %Y}", style: { color: t.inkSoft, fontSize: "14px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    max: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return `${this.value}%`;
      },
    },
    title: { text: "Drawdown from Peak", style: { color: t.inkSoft, fontSize: "16px" } },
    plotLines: [
      {
        value: 0,
        color: t.inkSoft,
        width: 1.5,
        zIndex: 3,
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    xDateFormat: "%Y-%m-%d",
    valueDecimals: 2,
    valueSuffix: "%",
  },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 2.5,
      color: t.palette[4],
      fillColor: {
        linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
        stops: [
          [0, Highcharts.color(t.palette[4]).setOpacity(0.5).get("rgba")],
          [1, Highcharts.color(t.palette[4]).setOpacity(0.08).get("rgba")],
        ],
      },
      marker: { enabled: false, states: { hover: { enabled: false } } },
      threshold: 0,
    },
  },
  series: [
    {
      name: "Drawdown",
      data: drawdownPoints,
      zIndex: 1,
    },
    {
      type: "scatter",
      name: "Maximum drawdown",
      data: [[dates[maxDrawdownIndex], maxDrawdown]],
      color: t.ink,
      marker: { symbol: "circle", radius: 6, lineWidth: 1.5, lineColor: t.pageBg },
      dataLabels: {
        enabled: true,
        format: `Max DD: ${maxDrawdown.toFixed(1)}%`,
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
        y: 28,
      },
      zIndex: 2,
      enableMouseTracking: true,
    },
    {
      type: "scatter",
      name: "Recovery point",
      data: recoveryPoints,
      color: t.palette[0],
      marker: { symbol: "diamond", radius: 4, lineWidth: 1.5, lineColor: t.pageBg },
      zIndex: 2,
      enableMouseTracking: true,
    },
  ],
});
