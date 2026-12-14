// anyplot.ai
// curve-bias-variance-tradeoff: Bias-Variance Tradeoff Curve
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${alpha})`;
};

// Columns: set these to your data's column names
const COMPLEXITY = "Model Complexity (polynomial degree)"; // role: model_complexity
const BIAS = "Bias²"; // role: bias_squared
const VARIANCE = "Variance"; // role: variance
const IRREDUCIBLE = "Irreducible Error"; // role: irreducible_error
const TOTAL = "Total Error"; // role: total_error

// Data: theoretical curves, deterministic; replace with your own records
const data = Array.from({ length: 60 }, (_, i) => {
  const c = 1 + (i * 14) / 59;
  const bias = 6 / (1 + c);
  const variance = 0.018 * c * c;
  return {
    [COMPLEXITY]: c,
    [BIAS]: bias,
    [VARIANCE]: variance,
    [IRREDUCIBLE]: 0.5,
    [TOTAL]: bias + variance + 0.5,
  };
});

// Plot: reads only data and the constants above
const complexity = data.map((d) => d[COMPLEXITY]);
const xMin = Math.min(...complexity);
const xMax = Math.max(...complexity);
const lastIdx = data.length - 1;
const optimal = data.reduce((best, d) => (d[TOTAL] < best[TOTAL] ? d : best));
const optimalComplexity = optimal[COMPLEXITY];

// [x, y] pairs so each value lands at its real complexity coordinate.
const asPairs = (key) => data.map((d) => [d[COMPLEXITY], d[key]]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "spline",
    backgroundColor: "transparent",
    animation: false,
    spacingRight: 110,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "curve-bias-variance-tradeoff · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${TOTAL} = ${BIAS} + ${VARIANCE} + ${IRREDUCIBLE}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: xMin,
    max: xMax,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: {
      text: COMPLEXITY,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    plotBands: [
      {
        from: xMin,
        to: optimalComplexity,
        color: t.grid,
        label: {
          text: "Underfitting zone",
          align: "left",
          x: 12,
          verticalAlign: "top",
          y: 24,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
      {
        from: optimalComplexity,
        to: xMax,
        color: hexToRgba(t.amber, 0.1),
        label: {
          text: "Overfitting zone",
          align: "center",
          verticalAlign: "top",
          y: 24,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
    plotLines: [
      {
        value: optimalComplexity,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "ShortDash",
        zIndex: 4,
        label: {
          text: `Optimal complexity ≈ ${optimalComplexity.toFixed(1)}`,
          rotation: 0,
          align: "left",
          x: 8,
          y: 20,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  yAxis: {
    min: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: {
      text: "Prediction Error (MSE)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      lineWidth: 3,
      enableMouseTracking: false,
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "allow",
        align: "left",
        x: 8,
        y: 2,
        style: { fontSize: "14px", fontWeight: "600", textOutline: "none" },
        formatter: function () {
          return this.point.index === lastIdx ? this.series.name : null;
        },
      },
    },
  },
  series: [
    {
      name: BIAS,
      data: asPairs(BIAS),
      color: t.palette[0],
      dataLabels: { style: { color: t.palette[0] } },
    },
    {
      name: VARIANCE,
      data: asPairs(VARIANCE),
      color: t.palette[1],
      dashStyle: "LongDash",
      dataLabels: { style: { color: t.palette[1] } },
    },
    {
      name: IRREDUCIBLE,
      data: asPairs(IRREDUCIBLE),
      color: t.inkSoft,
      dashStyle: "ShortDot",
      lineWidth: 2,
      dataLabels: {
        style: { color: t.inkSoft },
        align: "left",
        x: 10,
        y: -10,
        formatter: function () {
          return this.point.index === 0 ? this.series.name : null;
        },
      },
    },
    {
      name: TOTAL,
      data: asPairs(TOTAL),
      color: t.ink,
      lineWidth: 4,
      zIndex: 3,
      dataLabels: { style: { color: t.ink } },
    },
    {
      type: "scatter",
      name: "Optimal complexity",
      data: [[optimalComplexity, optimal[TOTAL]]],
      color: t.ink,
      marker: {
        enabled: true,
        symbol: "circle",
        radius: 7,
        fillColor: t.ink,
        lineColor: t.pageBg,
        lineWidth: 2,
      },
      dataLabels: { enabled: false },
      zIndex: 5,
    },
  ],
});
