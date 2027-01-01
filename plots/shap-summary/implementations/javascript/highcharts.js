// anyplot.ai
// shap-summary: SHAP Summary Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const ROW_HALF = 0.5; // half the height of one feature row, in row units
const JITTER = 0.62; // total vertical spread of the dots inside a row
const BAR_BANDS = 60; // thin bands that make up the colorbar
// Hover shows feature values rescaled linearly from each feature's present
// min..max onto these real-world ranges [min, max]; the picture is unaffected.
const DISPLAY_RANGE = {
  "Living Area (sqft)": [500, 3100],
  Bathrooms: [1, 4.5],
  "House Age (years)": [0, 95],
  "Garage Spaces": [0, 3],
  "Lot Size (acres)": [0.05, 0.95],
  "Distance to Downtown (km)": [0.5, 35],
  "Walk Score": [2, 98],
};

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature_names
const SHAP = "SHAP value (impact on predicted price, $1,000s)"; // role: shap_values
const FEATURE_VALUE = "Feature value"; // role: feature_values

// Deterministic fixed-seed LCG (the browser has no seeded RNG)
let seed = 42;
function rand() {
  seed = (1664525 * seed + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * rand());
}

// Data: replace this block with your own records, one object per sample and feature
const N_SAMPLES = 180;
// Synthetic gradient-boosted house-price model: raw feature values, and the
// SHAP contribution each one makes, in $1,000s of predicted price. House Age
// is non-linear: both historic and brand-new homes earn a premium.
const specs = [
  ["Living Area (sqft)", 1450, 480, (z, n) => 26 * z + n],
  ["Bathrooms", 2, 0.9, (z, n) => 14 * z + n],
  ["House Age (years)", 28, 16, (z, n) => 9 * z ** 2 - 6 + n * 0.8],
  ["Garage Spaces", 1.6, 0.8, (z, n) => 8 * z + n * 0.7],
  ["Lot Size (acres)", 0.35, 0.18, (z, n) => 7 * z + n * 0.7],
  ["Distance to Downtown (km)", 12, 7, (z, n) => -11 * z + n],
  ["Walk Score", 55, 22, (z, n) => 6 * z + n * 0.8],
];
const data = specs.flatMap(([name, mean, sd, effect]) => {
  const raw = Array.from({ length: N_SAMPLES }, () => mean + randNormal() * sd);
  const m = raw.reduce((a, b) => a + b, 0) / raw.length;
  const s = Math.sqrt(raw.reduce((a, b) => a + (b - m) ** 2, 0) / raw.length);
  return raw.map((v) => ({
    [FEATURE]: name,
    [SHAP]: effect((v - m) / s, randNormal() * 4),
    [FEATURE_VALUE]: v,
  }));
});

// Plot: reads only data and the constants above
// Rank features by mean absolute SHAP value, most important at the top.
const names = [...new Set(data.map((d) => d[FEATURE]))];
const rows = names.map((name) => {
  const recs = data.filter((d) => d[FEATURE] === name);
  const vals = recs.map((d) => d[FEATURE_VALUE]);
  return {
    name,
    recs,
    lo: Math.min(...vals),
    hi: Math.max(...vals),
    meanAbs: recs.reduce((a, d) => a + Math.abs(d[SHAP]), 0) / recs.length,
  };
});
rows.sort((a, b) => b.meanAbs - a.meanAbs);
const categories = rows.map((r) => r.name);

// The coloraxis module is not loaded, so interpolate each dot's fill along the
// Imprint diverging marks stops by hand and draw the matching colorbar below.
const hexToRgb = (hex) => {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
};
function valueColor(ratio) {
  const stops = t.divMarks;
  const k = Math.min(stops.length - 1, Math.max(1, stops.findIndex(([p]) => p >= ratio)));
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const f = Math.min(1, Math.max(0, (ratio - p0) / (p1 - p0)));
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  return `rgb(${a.map((c, i) => Math.round(c + (b[i] - c) * f)).join(", ")})`;
}

// Feature value as shown on hover: linear rescale of the row's present range.
function displayValue(row, v) {
  const range = DISPLAY_RANGE[row.name];
  if (!range || row.hi === row.lo) return v;
  return range[0] + ((v - row.lo) / (row.hi - row.lo)) * (range[1] - range[0]);
}

// One dot per sample per feature, jittered inside its own row.
const points = rows.flatMap((row, rowIndex) =>
  row.recs.map((d) => ({
    x: d[SHAP],
    y: rowIndex + (rand() - 0.5) * JITTER,
    // divMarks runs red (0) to blue (1); low feature values are blue, high are red.
    color: valueColor(1 - (d[FEATURE_VALUE] - row.lo) / (row.hi - row.lo)),
    custom: {
      feature: row.name,
      featureValue: displayValue(row, d[FEATURE_VALUE]),
    },
  })),
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 170,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        // Manual colorbar mirroring the diverging ramp used for the dot fills.
        // Built from thin bands: fragment-url gradients don't resolve on the
        // harness's about:blank document.
        const chart = this;
        const barWidth = 26;
        const barX = chart.plotLeft + chart.plotWidth + 46;
        const barY = chart.plotTop;
        const barHeight = chart.plotHeight;
        const bandHeight = barHeight / BAR_BANDS;
        for (let i = 0; i < BAR_BANDS; i++) {
          chart.renderer
            .rect(barX, barY + barHeight - (i + 1) * bandHeight, barWidth, bandHeight + 0.5)
            .attr({ fill: valueColor(1 - (i + 0.5) / BAR_BANDS) })
            .add();
        }
        chart.renderer
          .rect(barX, barY, barWidth, barHeight)
          .attr({ fill: "none", stroke: t.inkSoft, "stroke-width": 1 })
          .add();
        chart.renderer
          .text("High", barX + barWidth + 10, barY + 14)
          .css({ color: t.inkSoft, fontSize: "14px" })
          .add();
        chart.renderer
          .text("Low", barX + barWidth + 10, barY + barHeight)
          .css({ color: t.inkSoft, fontSize: "14px" })
          .add();
        chart.renderer
          .text(FEATURE_VALUE, barX + barWidth + 58, barY + barHeight / 2)
          .attr({ rotation: 90, align: "center" })
          .css({ color: t.inkSoft, fontSize: "16px" })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "shap-summary · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Gradient-boosted house-price model · ${data.length / names.length} samples`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormat: `<b>{point.custom.feature}</b><br/>${FEATURE_VALUE}: {point.custom.featureValue:.2f}<br/>SHAP value: {point.x:.2f}`,
  },
  xAxis: {
    title: { text: SHAP, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1.5, dashStyle: "ShortDash", zIndex: 3 }],
  },
  yAxis: {
    categories,
    reversed: true,
    tickPositions: categories.map((_, i) => i),
    minPadding: 0.09,
    maxPadding: 0.09,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    // Faint focal band on the most important feature (row 0).
    plotBands: [{ from: -ROW_HALF, to: ROW_HALF, color: t.elevatedBg, zIndex: 0 }],
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 5, lineWidth: 0.5, lineColor: t.pageBg, fillOpacity: 0.75 },
    },
  },
  series: [{ name: "SHAP values", showInLegend: false, data: points }],
});
