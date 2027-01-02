// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;

// Spectral classes, hot to cool, in the conventional blue → white → yellow →
// orange → red progression (Imprint members plus two pale tones for A and F).
const SPECTRAL_COLORS = {
  O: "#4467A3",
  B: "#2ABCCD",
  A: "#F0EFE8",
  F: "#F0E7BE",
  G: "#DDCC77",
  K: "#BD8233",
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
// Main sequence anchors (temperature K, luminosity L☉), joined in log-log
const MAIN_SEQUENCE = [
  [2500, 0.0007],
  [3000, 0.003],
  [5772, 1],
  [10000, 40],
  [35000, 100000],
  [40000, 190000],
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
// Redraw until the value lands in range, so no star piles up on a limit
function gaussIn(mean, std, lo, hi) {
  for (;;) {
    const v = gauss(mean, std);
    if (v >= lo && v <= hi) return v;
  }
}
// Luminosity of the main sequence at a temperature, by log-log interpolation
function mainSequenceLuminosity(temperature) {
  const i = Math.min(MAIN_SEQUENCE.length - 1, Math.max(1, MAIN_SEQUENCE.findIndex(([T]) => T >= temperature)));
  const [[t0, l0], [t1, l1]] = [MAIN_SEQUENCE[i - 1], MAIN_SEQUENCE[i]];
  const f = (Math.log10(temperature) - Math.log10(t0)) / (Math.log10(t1) - Math.log10(t0));
  return Math.pow(10, Math.log10(l0) + f * (Math.log10(l1) - Math.log10(l0)));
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

// Main sequence: a few hot O stars, then a population skewed cool down to M dwarfs
for (let i = 0; i < 220; i++) {
  const logT = i < 8 ? 4.48 + 0.11 * rand() : gaussIn(3.72, 0.28, Math.log10(2500), Math.log10(29000));
  const temperature = Math.pow(10, logT);
  const luminosity = mainSequenceLuminosity(temperature) * Math.pow(10, gauss(0, 0.15));
  addStar("Main sequence", "MS", i, temperature, luminosity);
}
// Red giants: cool, but 10-1000x solar luminosity.
for (let i = 0; i < 38; i++) {
  const temperature = gaussIn(4300, 500, 3200, 5200);
  addStar("Red giants", "RG", i, temperature, Math.pow(10, gauss(1.8, 0.35)));
}
// Supergiants: wide temperature range, extreme luminosity.
for (let i = 0; i < 16; i++) {
  const temperature = gaussIn(8000, 5500, 3000, 28000);
  addStar("Supergiants", "SG", i, temperature, Math.pow(10, gauss(4.7, 0.4)));
}
// White dwarfs: hot but tiny, so faint.
for (let i = 0; i < 26; i++) {
  const temperature = gaussIn(15000, 6000, 6000, 38000);
  addStar("White dwarfs", "WD", i, temperature, Math.pow(10, gauss(-2.7, 0.4)));
}
// The Sun: 5772 K, 1 L☉
data.push({
  [TEMPERATURE]: 5772,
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

// A log axis cannot place a missing or non-positive value
const plottable = data.filter((d) => d[TEMPERATURE] > 0 && d[LUMINOSITY] > 0);
const regions = [...new Set(plottable.filter((d) => d[STAR] !== SUN_NAME).map((d) => d[REGION]))];
const temps = plottable.map((d) => d[TEMPERATURE]);
const lums = plottable.map((d) => d[LUMINOSITY]);

const sunLabel = {
  enabled: true,
  format: "☉ Sun",
  align: "right",
  x: -4,
  y: 36,
  style: { color: t.ink, fontSize: "15px", fontWeight: "700", textOutline: "none" },
};
const toPoint = (d) => {
  const shape = SHAPES[Math.max(0, regions.indexOf(d[REGION])) % SHAPES.length];
  const isSun = d[STAR] === SUN_NAME;
  return {
    x: d[TEMPERATURE],
    y: d[LUMINOSITY],
    spectral_type: d[SPECTRAL],
    star_name: d[STAR],
    marker: isSun ? { symbol: "circle", radius: 9, lineWidth: 2, lineColor: t.ink } : shape,
    dataLabels: isSun ? sunLabel : undefined,
  };
};

// One series per spectral class: the legend entry hides and restores exactly its stars
const classSeries = spectralTypes.map((type) => ({
  name: type,
  color: spectralColor(type),
  data: plottable.filter((d) => d[SPECTRAL] === type).map(toPoint),
  marker: { symbol: "circle", radius: 6 },
}));

// Region names, written beside their own populations, clear of the stars
const REGION_LABELS = [
  { region: "Main sequence", x: 11000, y: 0.2 },
  { region: "Red giants", x: 4300, y: 1100 },
  { region: "Supergiants", x: 8000, y: 600000 },
  { region: "White dwarfs", x: 15000, y: 0.00012 },
];
const labelSeries = {
  name: "Region labels",
  type: "scatter",
  data: REGION_LABELS.filter((l) => regions.includes(l.region)).map((l) => ({ x: l.x, y: l.y, name: l.region })),
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  states: { inactive: { opacity: 1 } },
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    style: { color: t.ink, fontSize: "17px", fontWeight: "700", fontStyle: "italic", textOutline: "none" },
  },
};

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
    text: "Synthetic stellar population · marker color = spectral type (legend), shape = region (labeled)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    type: "logarithmic",
    reversed: true,
    min: Math.min(...temps) / 1.1,
    max: Math.max(...temps) * 1.1,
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
    max: Math.max(...lums) * 8,
    startOnTick: false,
    endOnTick: false,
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
      marker: { lineWidth: 0.75, lineColor: t.inkSoft },
    },
  },
  series: [...classSeries, labelSeries],
});
