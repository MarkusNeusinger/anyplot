// anyplot.ai
// histogram-returns-distribution: Returns Distribution Histogram
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Seeded generator and normal density: pure helpers used by the data and the fitted curve
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(1103515245, state) + 12345) >>> 0;
    return state / 4294967296;
  };
}
function normalPdf(x, mu, sigma) {
  return Math.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * Math.sqrt(2 * Math.PI));
}

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const RETURN = "Daily Return (%)"; // role: returns

// Data
const data = (() => {
  const rand = makeLcg(20260215);
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const rows = [];
  const day = new Date(Date.UTC(2025, 0, 1));
  for (let i = 0; i < 252; i++) {
    while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
    let z = randNormal();
    if (i % 23 === 0) z -= 1.8; // rare drawdown days -> negative skew, fat left tail
    if (i % 41 === 0) z += 1.3; // rare rally days
    rows.push({ [DAY]: day.toISOString().slice(0, 10), [RETURN]: 0.04 + 1.1 * z });
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot
// Sample statistics
const returns = data.map((d) => d[RETURN]).filter((v) => v != null);
const nObs = returns.length;
const mean = returns.reduce((a, b) => a + b, 0) / nObs;
const m2 = returns.reduce((a, b) => a + (b - mean) ** 2, 0) / nObs;
const std = Math.sqrt((m2 * nObs) / (nObs - 1));
const m3 = returns.reduce((a, b) => a + (b - mean) ** 3, 0) / nObs;
const m4 = returns.reduce((a, b) => a + (b - mean) ** 4, 0) / nObs;
const skewness = m3 / Math.pow(m2, 1.5);
const kurtosis = m4 / (m2 * m2) - 3; // excess kurtosis

// Histogram (density-normalized)
const binCount = 30;
const minR = Math.min(...returns);
const maxR = Math.max(...returns);
const binWidth = (maxR - minR) / binCount;
const counts = new Array(binCount).fill(0);
returns.forEach((r) => {
  const idx = Math.min(binCount - 1, Math.max(0, Math.floor((r - minR) / binWidth)));
  counts[idx]++;
});
const density = counts.map((c) => c / (nObs * binWidth));
const binCenters = density.map((_, i) => minR + (i + 0.5) * binWidth);

const tailLo = mean - 2 * std;
const tailHi = mean + 2 * std;
const bodyData = [];
const tailData = [];
binCenters.forEach((c, i) => {
  const inTail = c < tailLo || c > tailHi;
  tailData.push({ x: c, y: inTail ? density[i] : null });
  bodyData.push({ x: c, y: inTail ? null : density[i] });
});

// Fitted normal curve
const curvePoints = 100;
const curveData = [];
for (let i = 0; i <= curvePoints; i++) {
  const x = minR + (i / curvePoints) * (maxR - minR);
  curveData.push([x, normalPdf(x, mean, std)]);
}

const title = "histogram-returns-distribution · javascript · highcharts · anyplot.ai";
const subtitle =
  "Skews " + (skewness < 0 ? "negative" : "positive") + " (skew " + skewness.toFixed(2) +
  ") — fat " + (skewness < 0 ? "left" : "right") + " tail beyond ±2σ is the story here";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        const chart = this;
        const row = (label, value, valueColor) =>
          '<div style="display:flex;justify-content:space-between;gap:18px;">' +
          '<span style="color:' + t.inkSoft + ';">' + label + "</span>" +
          '<b style="color:' + (valueColor || t.ink) + ';">' + value + "</b></div>";
        const statsText =
          '<div style="font-weight:700;font-size:12px;letter-spacing:0.06em;' +
          'text-transform:uppercase;color:' + t.ink + ';margin-bottom:6px;">Statistics</div>' +
          row("Mean", mean.toFixed(2) + "%") +
          row("Std Dev", std.toFixed(2) + "%") +
          row("Skewness", skewness.toFixed(2)) +
          row("Kurtosis", kurtosis.toFixed(2));
        chart.renderer
          .label(statsText, chart.plotLeft + 12, chart.plotTop + 10, undefined, undefined, undefined, true)
          .css({ color: t.inkSoft, fontSize: "14px", lineHeight: "20px" })
          .attr({
            fill: t.elevatedBg,
            stroke: t.inkSoft,
            "stroke-width": 1,
            padding: 12,
            r: 6,
            zIndex: 5,
            shadow: { color: "#000000", offsetX: 0, offsetY: 2, opacity: 0.18, width: 6 },
          })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: title, style: { color: t.ink, fontSize: "21px", fontWeight: "600" } },
  subtitle: { text: subtitle, style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    title: { text: RETURN, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.1f}%" },
    plotLines: [
      {
        value: tailLo,
        color: t.inkSoft,
        dashStyle: "ShortDash",
        width: 1,
        label: { text: "-2σ", style: { color: t.inkSoft, fontSize: "14px" }, y: -6 },
      },
      {
        value: tailHi,
        color: t.inkSoft,
        dashStyle: "ShortDash",
        width: 1,
        label: { text: "+2σ", style: { color: t.inkSoft, fontSize: "14px" }, y: -6 },
      },
    ],
  },
  yAxis: {
    title: { text: "Density", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: '<span style="font-size:12px">' + RETURN + ": <b>{point.x:.2f}%</b></span><br/>",
    pointFormat: "{series.name}<br/>Density: <b>{point.y:.3f}</b> per %",
  },
  plotOptions: {
    column: {
      pointPadding: 0,
      groupPadding: 0,
      grouping: false,
      borderWidth: 1,
      borderColor: t.pageBg,
      pointRange: binWidth,
      animation: false,
    },
    series: { animation: false },
  },
  series: [
    { name: "Within ±2σ", type: "column", data: bodyData, color: t.palette[0] },
    {
      name: "Beyond ±2σ (tail)",
      type: "column",
      data: tailData,
      color: {
        linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
        stops: [
          [0, t.amber],
          [1, Highcharts.color(t.amber).setOpacity(0.55).get("rgba")],
        ],
      },
    },
    {
      name: "Normal Distribution",
      type: "spline",
      data: curveData,
      color: t.ink,
      dashStyle: "ShortDash",
      lineWidth: 2.5,
      marker: { enabled: false },
    },
  ],
});
