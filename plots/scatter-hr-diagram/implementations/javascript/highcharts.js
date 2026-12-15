// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Spectral classes, hot to cool. Imprint has no true "orange"/"white" hue, so
// only the two strongest conventions (hot O/B = blue, cool M = red) keep their
// semantic match; the mid-range classes take distinguishable Imprint members.
// Every class is spelled out in the legend, so the mapping reads as a key.
const SPECTRAL_COLORS = {
  O: "#2ABCCD",
  B: "#4467A3",
  A: "#C475FD",
  F: "#BD8233",
  G: "#009E73",
  K: "#954477",
  M: "#AE3030",
};
// Lower temperature bound (K) of each class, hot to cool
const SPECTRAL_MIN = [
  ["O", 30000],
  ["B", 10000],
  ["A", 7500],
  ["F", 6000],
  ["G", 5200],
  ["K", 3700],
  ["M", 0],
];
// Marker shape per region, in order of appearance in the data
const SHAPES = [
  { symbol: "circle", radius: 5 },
  { symbol: "diamond", radius: 7 },
  { symbol: "triangle", radius: 8 },
  { symbol: "square", radius: 5 },
  { symbol: "triangle-down", radius: 8 },
];

// Deterministic PRNG (LCG, fixed seed) — the browser has no seeded random
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gauss(mean, std) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const TEMPERATURE = "Surface Temperature (K)"; // role: temperature
const LUMINOSITY = "Luminosity (L☉, log scale)"; // role: luminosity
const SPECTRAL = "Spectral type"; // role: spectral_type
const STAR = "Star"; // role: star_name
const REGION = "Region"; // role: region
const SUN_NAME = "Sun"; // the one star drawn as the reference marker
const SUN_REGION = "Sun (reference)";

// Data: replace this block with your own records, one object per row
const data = [];
function addStar(region, prefix, i, temperature, luminosity) {
  const spectral = SPECTRAL_MIN.find(([, min]) => temperature >= min)[0];
  data.push({
    [TEMPERATURE]: temperature,
    [LUMINOSITY]: luminosity,
    [SPECTRAL]: spectral,
    [STAR]: `${prefix}-${i + 1}`,
    [REGION]: region,
  });
}

// Main sequence: luminosity follows the mass-luminosity relation
// (L ~ T^5.3, calibrated so the Sun sits on the curve); skewed cool.
for (let i = 0; i < 220; i++) {
  const logT = gauss(3.72, 0.28);
  const temperature = Math.min(33000, Math.max(2800, Math.pow(10, logT)));
  const luminosity = Math.pow(temperature / 5778, 5.3) * Math.pow(10, gauss(0, 0.15));
  addStar("Main sequence", "MS", i, temperature, luminosity);
}
// Red giants: cool, but 10-1000x solar luminosity.
for (let i = 0; i < 38; i++) {
  const temperature = Math.max(3200, Math.min(5200, gauss(4300, 500)));
  addStar("Red giants", "RG", i, temperature, Math.pow(10, gauss(1.8, 0.35)));
}
// Supergiants: wide temperature range, extreme luminosity.
for (let i = 0; i < 16; i++) {
  const temperature = Math.max(3000, Math.min(28000, gauss(8000, 5500)));
  addStar("Supergiants", "SG", i, temperature, Math.pow(10, gauss(4.7, 0.4)));
}
// White dwarfs: hot but tiny, so faint.
for (let i = 0; i < 26; i++) {
  const temperature = Math.max(6000, Math.min(38000, gauss(15000, 6000)));
  addStar("White dwarfs", "WD", i, temperature, Math.pow(10, gauss(-2.7, 0.4)));
}
// The Sun: 5778 K, 1 L☉
data.push({
  [TEMPERATURE]: 5778,
  [LUMINOSITY]: 1.0,
  [SPECTRAL]: "G",
  [STAR]: SUN_NAME,
  [REGION]: SUN_REGION,
});

// Plot: reads only data and the constants above
const spectralOrder = SPECTRAL_MIN.map(([letter]) => letter);
const spectralTypes = [...new Set(data.map((d) => d[SPECTRAL]))].sort(
  (a, b) => (spectralOrder.indexOf(a) + 1 || 99) - (spectralOrder.indexOf(b) + 1 || 99),
);
const spectralColor = (type) =>
  SPECTRAL_COLORS[type] ?? t.palette[spectralTypes.indexOf(type) % t.palette.length];

const toPoint = (d) => ({
  x: d[TEMPERATURE],
  y: d[LUMINOSITY],
  color: spectralColor(d[SPECTRAL]),
  spectral_type: d[SPECTRAL],
  star_name: d[STAR],
});

// A log axis cannot place a missing or non-positive value
const plottable = data.filter((d) => d[TEMPERATURE] > 0 && d[LUMINOSITY] > 0);
const stars = plottable.filter((d) => d[STAR] !== SUN_NAME);
const sunRows = plottable.filter((d) => d[STAR] === SUN_NAME);
const regions = [...new Set(stars.map((d) => d[REGION]))];
const temps = plottable.map((d) => d[TEMPERATURE]);
const lums = plottable.map((d) => d[LUMINOSITY]);

const regionSeries = regions.map((region, i) => ({
  name: region,
  color: t.inkSoft,
  data: stars.filter((d) => d[REGION] === region).map(toPoint),
  marker: SHAPES[i % SHAPES.length],
}));

const sunSeries = sunRows.length
  ? [
      {
        name: sunRows[0][REGION],
        color: t.inkSoft,
        data: sunRows.map((d) => ({
          ...toPoint(d),
          marker: { symbol: "circle", radius: 9, lineWidth: 2, lineColor: t.ink },
          dataLabels: {
            enabled: true,
            format: "☉ Sun",
            align: "left",
            x: 12,
            y: 4,
            style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
          },
        })),
        marker: { symbol: "circle", radius: 9 },
      },
    ]
  : [];

// Legend-only entries: one swatch per spectral class drawn, so hue (class)
// reads independently from marker shape (region).
const spectralLegend = spectralTypes.map((type) => ({
  name: type,
  color: spectralColor(type),
  data: [],
  marker: { symbol: "circle", radius: 6 },
  enableMouseTracking: false,
  showInLegend: true,
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "scatter-hr-diagram · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Synthetic stellar population · marker color = spectral type, shape = region",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    type: "logarithmic",
    reversed: true,
    min: Math.min(...temps),
    max: Math.max(...temps) * 1.17,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: LUMINOSITY, style: { color: t.inkSoft, fontSize: "16px" } },
    type: "logarithmic",
    min: Math.min(...lums) / 2,
    max: Math.max(...lums) * 2,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    pointFormat: "{point.star_name} ({point.spectral_type})<br/>T: {point.x:.0f} K<br/>L: {point.y:.4f} L☉",
  },
  plotOptions: {
    series: {
      animation: false,
      marker: { lineWidth: 0.5, lineColor: t.pageBg },
    },
  },
  series: [...regionSeries, ...sunSeries, ...spectralLegend],
});
