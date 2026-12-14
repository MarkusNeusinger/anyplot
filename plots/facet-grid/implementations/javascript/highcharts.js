// anyplot.ai
// facet-grid: Faceted Grid Plot
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

// Only the core `highcharts` bundle is loaded (no highcharts-more / grid module),
// so the facet grid is built the way Highcharts' own "small multiples" demo does
// it: one xAxis/yAxis pair per cell, each pinned to a percentage rectangle of
// the shared plot area via top/left/width/height, all sharing the same min/max
// so every panel reads off the same scale. Row and column strip labels are
// drawn with the core SVG renderer, mirroring ggplot2's facet_grid strips.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RAINFALL = "Rainfall (mm)"; // role: x
const YIELD = "Yield (tons/hectare)"; // role: y
const SOIL = "Soil type"; // role: row_facet
const FERTILIZER = "Fertilizer"; // role: col_facet

// Data: replace this block with your own records, one object per row
// Crop yield vs. rainfall, faceted by soil type (rows) x fertilizer (columns)
const records = [];
{
  let seed = 42;
  const rand = () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
  const randNormal = (mean, std) =>
    mean + std * Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  const soilEffect = { "Clay Soil": 0.6, "Sandy Soil": 0 };
  const fertilizerEffect = { "No Fertilizer": 0, Organic: 1.1, Synthetic: 1.9 };
  for (const soil of Object.keys(soilEffect)) {
    for (const fertilizer of Object.keys(fertilizerEffect)) {
      for (let i = 0; i < 50; i += 1) {
        const rainfall = 250 + rand() * 700;
        const yieldTons =
          2.2 + rainfall * 0.0028 + soilEffect[soil] + fertilizerEffect[fertilizer] + randNormal(0, 0.35);
        records.push({
          [RAINFALL]: Math.round(rainfall * 10) / 10,
          [YIELD]: Math.round(yieldTons * 100) / 100,
          [SOIL]: soil,
          [FERTILIZER]: fertilizer,
        });
      }
    }
  }
}
const data = records;

// Plot: reads only data and the constants above
const rows = [...new Set(data.map((d) => d[SOIL]))];
const cols = [...new Set(data.map((d) => d[FERTILIZER]))];
const valid = data.filter((d) => d[RAINFALL] != null && d[YIELD] != null);

// One shared scale for every panel, padded a little beyond the data
const xs = valid.map((d) => d[RAINFALL]);
const ys = valid.map((d) => d[YIELD]);
const xPad = (Math.max(...xs) - Math.min(...xs)) * 0.08;
const yPad = (Math.max(...ys) - Math.min(...ys)) * 0.08;
const X_MIN = Math.min(...xs) - xPad;
const X_MAX = Math.max(...xs) + xPad;
const Y_MIN = Math.min(...ys) - yPad;
const Y_MAX = Math.max(...ys) + yPad;

// Grid geometry (percentages of the shared plot area)
const COL_GUTTER_PCT = 4;
const ROW_GUTTER_PCT = 9;
const cellWidthPct = (100 - COL_GUTTER_PCT * (cols.length - 1)) / cols.length;
const cellHeightPct = (100 - ROW_GUTTER_PCT * (rows.length - 1)) / rows.length;
const cellLeftPct = (c) => c * (cellWidthPct + COL_GUTTER_PCT);
const cellTopPct = (r) => r * (cellHeightPct + ROW_GUTTER_PCT);

const xAxes = [];
const yAxes = [];
const series = [];
rows.forEach((rowFacet, r) => {
  cols.forEach((colFacet, c) => {
    const idx = r * cols.length + c;
    const points = valid
      .filter((d) => d[SOIL] === rowFacet && d[FERTILIZER] === colFacet)
      .map((d) => [d[RAINFALL], d[YIELD]]);
    const rect = {
      top: `${cellTopPct(r)}%`,
      height: `${cellHeightPct}%`,
      left: `${cellLeftPct(c)}%`,
      width: `${cellWidthPct}%`,
    };
    const isBottomRow = r === rows.length - 1;
    xAxes.push({
      ...rect,
      offset: 0,
      min: X_MIN,
      max: X_MAX,
      tickAmount: 4,
      startOnTick: false,
      endOnTick: false,
      // Only the bottom row draws the axis line + ticks, otherwise every
      // interior row leaves a floating bracket between facet rows.
      lineWidth: isBottomRow ? 1 : 0,
      tickWidth: isBottomRow ? 1 : 0,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      title: { text: null },
      labels: { enabled: isBottomRow, style: { color: t.inkSoft, fontSize: "14px" } },
    });
    yAxes.push({
      ...rect,
      offset: 0,
      min: Y_MIN,
      max: Y_MAX,
      tickAmount: 4,
      startOnTick: false,
      endOnTick: false,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      title: { text: null },
      labels: { enabled: c === 0, style: { color: t.inkSoft, fontSize: "14px" } },
    });

    series.push({
      type: "scatter",
      name: `${rowFacet} × ${colFacet}`,
      xAxis: idx,
      yAxis: idx,
      color: t.palette[0],
      data: points,
      marker: { radius: 4.5, symbol: "circle" },
      turboThreshold: 0,
      showInLegend: false,
    });

    // Least-squares trend line per panel, so the rainfall -> yield relationship
    // reads as the focal insight instead of something inferred from the scatter.
    const n = points.length;
    if (n > 1) {
      const sumX = points.reduce((acc, [x]) => acc + x, 0);
      const sumY = points.reduce((acc, [, y]) => acc + y, 0);
      const sumXY = points.reduce((acc, [x, y]) => acc + x * y, 0);
      const sumXX = points.reduce((acc, [x]) => acc + x * x, 0);
      const slope = (n * sumXY - sumX * sumY) / (n * sumXX - sumX * sumX);
      const intercept = (sumY - slope * sumX) / n;
      series.push({
        type: "line",
        xAxis: idx,
        yAxis: idx,
        color: t.inkSoft,
        opacity: 0.55,
        lineWidth: 1.5,
        dashStyle: "ShortDash",
        marker: { enabled: false },
        enableMouseTracking: false,
        showInLegend: false,
        data: [
          [X_MIN, intercept + slope * X_MIN],
          [X_MAX, intercept + slope * X_MAX],
        ],
      });
    }
  });
});

const TITLE = "facet-grid · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [125, 90, 105, 100],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE, style: { color: t.ink, fontSize: titleFontSize, fontWeight: "600" } },
  xAxis: xAxes,
  yAxis: yAxes,
  legend: { enabled: false },
  tooltip: { pointFormat: `${RAINFALL}: {point.x}<br/>${YIELD}: {point.y}` },
  plotOptions: { series: { animation: false } },
  series,
});

// Facet strip labels: column headers on top, row headers on the right
cols.forEach((label, c) => {
  const x = chart.plotLeft + ((cellLeftPct(c) + cellWidthPct / 2) / 100) * chart.plotWidth;
  chart.renderer
    .text(label, x, chart.plotTop - 14)
    .attr({ align: "center", zIndex: 5 })
    .css({ color: t.ink, fontSize: "15px", fontWeight: "600" })
    .add();
});

rows.forEach((label, r) => {
  const y = chart.plotTop + ((cellTopPct(r) + cellHeightPct / 2) / 100) * chart.plotHeight;
  chart.renderer
    .text(label, chart.plotLeft + chart.plotWidth + 22, y)
    .attr({ align: "center", rotation: -90, zIndex: 5 })
    .css({ color: t.ink, fontSize: "15px", fontWeight: "600" })
    .add();
});

// Shared axis titles, drawn once for the whole grid
chart.renderer
  .text(RAINFALL, chart.plotLeft + chart.plotWidth / 2, chart.plotTop + chart.plotHeight + 75)
  .attr({ align: "center", zIndex: 5 })
  .css({ color: t.inkSoft, fontSize: "16px" })
  .add();

chart.renderer
  .text(YIELD, 28, chart.plotTop + chart.plotHeight / 2)
  .attr({ align: "center", rotation: -90, zIndex: 5 })
  .css({ color: t.inkSoft, fontSize: "16px" })
  .add();
