// anyplot.ai
// funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EFFECT = "Log odds ratio";  // role: effect_size
const STD_ERROR = "Standard error (SE)";  // role: std_error

// Data: 18 RCTs comparing antidepressant vs placebo, replace with your own records
const data = [
  [0.45, 0.15], [0.30, 0.22], [0.62, 0.18], [0.20, 0.35],
  [0.55, 0.12], [-0.10, 0.40], [0.35, 0.28], [0.78, 0.55],
  [0.15, 0.45], [0.50, 0.20], [0.25, 0.30], [0.70, 0.14],
  [0.42, 0.38], [0.18, 0.50], [-0.08, 0.60], [0.65, 0.25],
  [0.38, 0.16], [0.52, 0.32],
].map(([effect, se]) => ({ [EFFECT]: effect, [STD_ERROR]: se }));

// Plot: reads only data and the constants above
// Fixed-effect (inverse-variance) pooled estimate
const weights = data.map((d) => 1 / d[STD_ERROR] ** 2);
const pooled = data.reduce((sum, d, i) => sum + weights[i] * d[EFFECT], 0) / weights.reduce((a, b) => a + b, 0);

// Pseudo 95% CI funnel: apex at (pooled, SE=0), base at (pooled ± 1.96 * seMax, seMax)
const seMax = Math.max(...data.map((d) => d[STD_ERROR])) * 1.1;
const ci = 1.96 * seMax;
const funnelLeft = [{ x: pooled, y: 0 }, { x: pooled - ci, y: seMax }];
const funnelRight = [{ x: pooled, y: 0 }, { x: pooled + ci, y: seMax }];
const xPad = ci * 1.08;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    plotBorderWidth: 0,
    style: { fontFamily: "inherit" }
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "funnel-meta-analysis · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: `Antidepressant vs Placebo · ${data.length} Randomized Controlled Trials`,
    style: { color: t.inkSoft, fontSize: "14px" }
  },
  xAxis: {
    title: { text: EFFECT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 0.5,
    min: pooled - xPad,
    max: pooled + xPad,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } }
  },
  yAxis: {
    title: { text: STD_ERROR, style: { color: t.inkSoft, fontSize: "16px" } },
    reversed: true,
    min: 0,
    max: seMax,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 0.5,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } }
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink }
  },
  tooltip: {
    formatter: function () {
      return `<b>${EFFECT}:</b> ${this.x.toFixed(2)}<br><b>${STD_ERROR}:</b> ${this.y.toFixed(2)}`;
    }
  },
  plotOptions: {
    series: { animation: false }
  },
  series: [
    {
      type: "scatter",
      name: `Studies (n = ${data.length})`,
      data: data.map((d) => [d[EFFECT], d[STD_ERROR]]),
      color: t.palette[0],
      marker: {
        radius: 7,
        symbol: "circle",
        lineColor: t.pageBg,
        lineWidth: 1.5
      },
      zIndex: 5
    },
    {
      // Pooled effect as a series for full lineWidth and label control
      type: "line",
      name: `Pooled OR = ${Math.exp(pooled).toFixed(2)}`,
      data: [
        {
          x: pooled,
          y: 0,
          dataLabels: {
            enabled: true,
            format: `Pooled OR = ${Math.exp(pooled).toFixed(2)}`,
            rotation: 0,
            align: "left",
            x: 6,
            y: 18,
            style: {
              color: t.ink,
              fontSize: "11px",
              fontWeight: "700",
              textOutline: "none"
            }
          }
        },
        { x: pooled, y: seMax }
      ],
      color: t.ink,
      lineWidth: 3,
      dashStyle: "Solid",
      marker: { enabled: false },
      enableMouseTracking: false,
      zIndex: 4
    },
    {
      type: "line",
      name: "95% CI Limits",
      data: funnelLeft,
      color: t.inkSoft,
      lineWidth: 1.5,
      dashStyle: "Dash",
      marker: { enabled: false },
      enableMouseTracking: false,
      zIndex: 3
    },
    {
      type: "line",
      data: funnelRight,
      color: t.inkSoft,
      lineWidth: 1.5,
      dashStyle: "Dash",
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 3
    },
    {
      // Null reference (log OR = 0, i.e. OR = 1) as a series for label control, no legend entry
      type: "line",
      data: [
        {
          x: 0,
          y: 0,
          dataLabels: {
            enabled: true,
            format: "Null (OR = 1)",
            rotation: 0,
            align: "right",
            x: -6,
            y: 18,
            style: {
              color: t.inkSoft,
              fontSize: "11px",
              fontWeight: "400",
              textOutline: "none"
            }
          }
        },
        { x: 0, y: seMax }
      ],
      color: t.inkSoft,
      lineWidth: 1.5,
      dashStyle: "ShortDash",
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 2
    }
  ]
});
