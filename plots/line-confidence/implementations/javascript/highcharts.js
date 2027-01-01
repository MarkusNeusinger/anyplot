// anyplot.ai
// line-confidence: Line Plot with Confidence Interval
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RATE = "Fertilizer Application Rate (kg/ha)"; // role: x
const YIELD = "Predicted Crop Yield (t/ha)"; // role: y
const LOWER = "Lower 95% bound (t/ha)"; // role: y_lower
const UPPER = "Upper 95% bound (t/ha)"; // role: y_upper

// Data: regression fit of crop yield against fertilizer rate. The 95% band
// follows the classic prediction-interval shape: narrowest near the mean of x
// and widening toward both extremes, unlike a forecast band.
let seed = 7;
function nextRandom() {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
}
const data = Array.from({ length: 41 }, (_, i) => {
  const rate = i * 5;
  const fit = 2.8 + 6.2 * (1 - Math.exp(-rate / 70)); // diminishing-returns fit
  const center = fit + (nextRandom() - 0.5) * 0.15; // small residual scatter
  const halfWidth = 1.96 * (0.15 + 0.00003 * (rate - 100) ** 2); // bowtie std. error
  return {
    [RATE]: rate,
    [YIELD]: Math.round(center * 100) / 100,
    [LOWER]: Math.round((center - halfWidth) * 100) / 100,
    [UPPER]: Math.round((center + halfWidth) * 100) / 100,
  };
});

// Plot: reads only data and the constants above
const bandFill = Highcharts.color(t.palette[0]).setOpacity(0.25).get();
const yMin = Math.min(...data.map((d) => d[LOWER]));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-confidence · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "26px", fontWeight: "700" },
  },
  subtitle: {
    text: "Crop yield vs. fertilizer application rate · regression fit with 95% confidence interval",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: {
      text: RATE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineWidth: 0,
    tickWidth: 0,
    gridLineColor: t.grid,
    tickInterval: 25,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: YIELD,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    // The stacking trick anchors an invisible spacer series at 0, which would
    // force the axis to start at 0; crop to the data's lower bound instead
    // (the spacer is transparent, so the stacking math is unaffected).
    min: yMin - 0.3,
    startOnTick: false,
    reversedStacks: true,
    lineWidth: 0,
    tickWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    symbolRadius: 2,
    itemDistance: 24,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: true,
    formatter() {
      // Read the row of the hovered rate so the box names that rate's own bounds
      const row = data.find((d) => d[RATE] === this.x);
      return (
        `<b>${RATE.split(" (")[0]}: ${this.x} kg/ha</b><br/>` +
        `Predicted yield: ${row[YIELD].toFixed(2)} t/ha<br/>` +
        `95% confidence interval: ${row[LOWER].toFixed(2)} \u2013 ${row[UPPER].toFixed(2)} t/ha`
      );
    },
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false },
      // Hovering must not fade the band: it keeps its resting opacity
      states: { inactive: { opacity: 1 } },
    },
  },
  series: [
    // Stacking order matters: Highcharts stacks the FIRST series in this array
    // as the cumulative top of the stack, and the LAST as the base at 0. So the
    // visible band goes first (rendering from y_lower to y_upper) and the
    // invisible spacer goes second (rendering from 0 to y_lower, hidden).
    {
      name: "95% confidence interval",
      type: "area",
      data: data.map((d) => [d[RATE], Math.round((d[UPPER] - d[LOWER]) * 100) / 100]),
      stacking: "normal",
      color: bandFill,
      fillOpacity: 1,
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: true,
    },
    {
      name: "Lower bound",
      type: "area",
      data: data.map((d) => [d[RATE], d[LOWER]]),
      stacking: "normal",
      color: "transparent",
      fillOpacity: 0,
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Predicted yield",
      type: "spline",
      data: data.map((d) => [d[RATE], d[YIELD]]),
      color: t.palette[0],
      lineWidth: 3.5,
      zIndex: 5,
      marker: {
        enabled: true,
        radius: 3.5,
        fillColor: t.palette[0],
        lineWidth: 1,
        lineColor: t.pageBg,
      },
      showInLegend: true,
    },
  ],
});
