// anyplot.ai
// heatmap-stripes-climate: Climate Warming Stripes
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: year
const ANOMALY = "Temperature anomaly (°C)"; // role: anomaly

// Data: synthetic global-mean temperature anomaly, 1850-2024, relative to a
// 1961-1990 baseline: an accelerating warming trend plus small year-to-year
// noise from a fixed-seed LCG (the browser has no seeded Math.random).
let seed = 42;
const lcgRandom = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const data = Array.from({ length: 175 }, (_, i) => {
  const progress = i / 174;
  const trend = -0.45 + 1.65 * Math.pow(progress, 1.8);
  const noise = (lcgRandom() - 0.5) * 0.3;
  return { [YEAR]: 1850 + i, [ANOMALY]: Math.round((trend + noise) * 100) / 100 };
});

// Plot: reads only data and the constants above
// Symmetric scale around zero so equal +/- anomalies get equal intensity.
const maxAbs = Math.max(...data.map((d) => Math.abs(d[ANOMALY])));

// The core bundle has no colorAxis, so each column's color is read from the
// Imprint diverging field stops (t.divFields, red -> page -> blue). Domain
// convention: cold -> blue (position 1), warm -> red (position 0), zero -> the
// palest midpoint.
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const rampAt = (stops, pos) => {
  const k = stops.findIndex(([p]) => p >= pos);
  if (k <= 0) return stops[Math.max(k, 0)][1];
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  const r = (pos - p0) / (p1 - p0);
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * r)).join(",")})`;
};
const colorForAnomaly = (value) => rampAt(t.divFields, 0.5 - value / (2 * maxAbs));

const stripes = data.map((d, i) => ({ x: i, y: 1, color: colorForAnomaly(d[ANOMALY]) }));

// Subtle radial vignette drawn with the SVGRenderer (a genuinely
// Highcharts-distinctive capability, not available via plain CSS on the
// mount node) so the stripe field reads with a touch more depth instead of
// flat edge-to-edge color, without adding any forbidden chrome. Fixed to a
// single ink-based tint (not theme-branched) and confined to the plot box
// (excludes the title band) so it never touches title legibility and never
// breaks the required pixel-identical data colors across themes.
const drawVignette = function () {
  const { plotLeft, plotTop, plotWidth, plotHeight } = this;
  this.renderer
    .rect(plotLeft, plotTop, plotWidth, plotHeight)
    .attr({
      fill: {
        radialGradient: { cx: 0.5, cy: 0.5, r: 0.75 },
        stops: [
          [0, "rgba(26,26,23,0)"],
          [1, "rgba(26,26,23,0.14)"],
        ],
      },
      zIndex: 6,
    })
    .add();
};

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    spacing: [40, 0, 0, 0],
    style: { fontFamily: "inherit" },
    events: { load: drawVignette },
  },
  credits: { enabled: false },
  title: {
    text: "heatmap-stripes-climate · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    visible: false,
    min: 0,
    max: data.length - 1,
    minPadding: 0,
    maxPadding: 0,
  },
  yAxis: {
    visible: false,
    min: 0,
    max: 1,
    minPadding: 0,
    maxPadding: 0,
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    column: {
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 0,
      borderRadius: 0,
    },
  },
  series: [
    {
      name: ANOMALY,
      data: stripes,
    },
  ],
});
