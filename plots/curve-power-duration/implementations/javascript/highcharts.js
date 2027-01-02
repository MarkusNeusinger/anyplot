// anyplot.ai
// curve-power-duration: Mean-Maximal Power Duration Curve
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DURATION = "Duration (s)"; // role: duration_s
const POWER = "Mean-maximal power (W)"; // role: power_w
const MODEL = "CP model power (W)"; // role: model_power_w

// Constants: spec-given reference durations (seconds) and axis ticks
const REFERENCES = [5, 60, 300, 1200];
const TICKS = [1, 5, 15, 30, 60, 300, 600, 1200, 3600, 18000];

// Data: replace this block with your own records, one object per row
// Well-trained cyclist. The empirical curve is a 3-parameter hyperbola plus
// noise, made non-increasing; the model P = CP + W'/t is then fitted to the
// 2-20 min efforts by least squares on work = CP * t + W'.
const N = 50; // empirical points, log-spaced from 1 s to 5 h
const STEPS = 4; // model samples per empirical interval
const LOG_MAX = Math.log(18000);
const FIT_MIN = 120; // fit window, seconds
const FIT_MAX = 1200;

let seed = 42;
function lcg() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967295;
}

const rows = [];
let prev = Infinity;
for (let i = 0; i < (N - 1) * STEPS + 1; i++) {
  const d = Math.exp((i / ((N - 1) * STEPS)) * LOG_MAX);
  let p = null;
  if (i % STEPS === 0) {
    const mp = 280 + 14000 / (d + 16);
    p = Math.min(prev, Math.max(282, mp + (lcg() - 0.5) * mp * 0.03));
    prev = p;
    p = Math.round(p * 10) / 10;
  }
  rows.push({ [DURATION]: d, [POWER]: p, [MODEL]: null });
}

const fitRows = rows.filter((r) => r[POWER] != null && r[DURATION] >= FIT_MIN && r[DURATION] <= FIT_MAX);
const mt = fitRows.reduce((s, r) => s + r[DURATION], 0) / fitRows.length;
const mw = fitRows.reduce((s, r) => s + r[DURATION] * r[POWER], 0) / fitRows.length;
const CP = fitRows.reduce((s, r) => s + (r[DURATION] - mt) * (r[DURATION] * r[POWER] - mw), 0) /
  fitRows.reduce((s, r) => s + (r[DURATION] - mt) ** 2, 0);
const W_PRIME = mw - CP * mt;
rows.forEach((r) => {
  r[MODEL] = CP + W_PRIME / r[DURATION];
});
const data = rows;

// Plot: reads only data and the constants above
const empirical = data.filter((d) => d[POWER] != null);
const cpLevel = Math.round(Math.min(...data.map((d) => d[MODEL])));
const yMin = Math.floor((cpLevel * 0.75) / 10) * 10;
const yMax = Math.ceil((Math.max(...empirical.map((d) => d[POWER])) * 1.08) / 50) * 50;

const fmtDuration = (v) => (v < 60 ? Math.round(v) + " s" : v < 3600 ? Math.round(v / 60) + " min" : Math.round(v / 3600) + " h");

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    plotBorderWidth: 0,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "curve-power-duration · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 20,
  },
  xAxis: {
    type: "logarithmic",
    tickPositions: TICKS.map((v) => Math.log10(v)), // log axis takes exponents
    minorTicks: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return TICKS.some((a) => Math.abs(this.value - a) / a < 0.01) ? fmtDuration(this.value) : "";
      },
    },
    title: {
      text: "Duration (log scale)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    plotLines: REFERENCES.map((v) => ({
      value: v,
      color: t.inkSoft,
      dashStyle: "Dash",
      width: 1.5,
      zIndex: 3,
      label: { text: fmtDuration(v), rotation: 0, y: 16, style: { color: t.inkSoft, fontSize: "13px" } },
    })),
  },
  yAxis: {
    title: {
      text: "Power (W)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: yMin,
    max: yMax,
    plotLines: [
      {
        value: cpLevel,
        color: t.inkSoft,
        dashStyle: "Dot",
        width: 1.5,
        zIndex: 2,
        label: {
          text: "CP ≈ " + cpLevel + " W",
          align: "left",
          x: 8,
          y: -6,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  legend: {
    enabled: true,
    align: "right",
    verticalAlign: "top",
    layout: "vertical",
    floating: true,
    x: -40,
    y: 95,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    padding: 10,
  },
  tooltip: {
    formatter: function () {
      return "<b>" + this.series.name + "</b><br/>Duration: " + fmtDuration(this.x) + "<br/>Power: " + this.y.toFixed(1) + " W";
    },
  },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false } },
  },
  series: [
    {
      name: "Mean-Maximal Power",
      data: empirical.map((d) => [d[DURATION], d[POWER]]),
      color: t.palette[0],
      lineWidth: 2.5,
      marker: {
        enabled: true,
        radius: 4.5,
        fillColor: t.palette[0],
        lineColor: t.pageBg,
        lineWidth: 1,
      },
      zIndex: 4,
    },
    {
      name: "CP Model (P = CP + W′/t)",
      data: data.map((d) => [d[DURATION], d[MODEL]]),
      color: t.palette[1],
      lineWidth: 2,
      dashStyle: "Dash",
      marker: { enabled: false },
      zIndex: 3,
    },
  ],
});
