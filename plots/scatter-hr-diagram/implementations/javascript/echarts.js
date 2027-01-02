// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const muted = t.theme === "dark" ? "#A8A79F" : "#6B6A63"; // theme-adaptive neutral (Imprint anchor, not exposed via tokens)

// Constants
// Spectral classes from hot to cool, with each class's lower temperature bound (K)
const SPEC_BOUNDS = [
  ["O", 30000],
  ["B", 10000],
  ["A", 7500],
  ["F", 6000],
  ["G", 5200],
  ["K", 3700],
  ["M", 0],
];
const SPEC_ORDER = SPEC_BOUNDS.map(([type]) => type);
// Conventional stellar colors from Imprint: blue-hot O/B -> grey A -> yellow-green F -> amber G -> ochre K -> red M
const SPEC_COLOR = {
  O: t.palette[2],
  B: t.palette[5],
  A: muted,
  F: t.palette[7],
  G: t.amber,
  K: t.palette[3],
  M: t.palette[4],
};
const RIMMED_TYPES = ["F", "G"]; // classes whose pale color needs a thin rim on the light page
// Where each region's caption sits on the diagram (temperature K, luminosity Lsun)
const REGION_CAPTION_AT = {
  "Main sequence": [16500, 25],
  "Red giants": [6100, 470],
  Supergiants: [18000, 700000],
  "White dwarfs": [26000, 0.008],
};
const SUN_NAME = "Sun";
// Ridge lines (temperature K, luminosity Lsun) the synthetic populations follow, cool to hot
const MAIN_SEQUENCE_RIDGE = [[3000, 0.003], [5772, 1], [10000, 40], [35000, 100000]];
const WHITE_DWARF_RIDGE = [[10000, 0.0015], [20000, 0.02]];

// Columns: set these to your data's column names
const TEMPERATURE = "Surface Temperature (K)"; // role: temperature
const LUMINOSITY = "Luminosity (L☉)"; // role: luminosity
const SPECTRAL_TYPE = "Spectral type"; // role: spectral_type
const STAR_NAME = "Star name"; // role: star_name
const REGION = "Region"; // role: region

// Data: replace this block with your own stars, one object per row
// (the sample is synthetic: four stellar populations plus the Sun)
let seed = 42;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296; // small LCG: the browser has no seeded Math.random
  return seed / 4294967296;
}
function uniform(min, max) {
  return min + rand() * (max - min);
}
function spectralType(temp) {
  return SPEC_BOUNDS.find(([, low]) => temp >= low)[0];
}
// Luminosity (log10) on a ridge at a given log10 temperature: straight segments in log-log, the end segments extended
function ridgeLogLum(ridge, logTemp) {
  const pts = ridge.map(([k, l]) => [Math.log10(k), Math.log10(l)]);
  const next = pts.findIndex(([x]) => x >= logTemp);
  const j = next === -1 ? pts.length - 1 : Math.max(next, 1);
  const [[x0, y0], [x1, y1]] = [pts[j - 1], pts[j]];
  return y0 + ((y1 - y0) * (logTemp - x0)) / (x1 - x0);
}
function star(region, logTemp, logLum, name = null) {
  const temp = Math.pow(10, logTemp);
  return {
    [TEMPERATURE]: temp,
    [LUMINOSITY]: Math.pow(10, logLum),
    [SPECTRAL_TYPE]: spectralType(temp),
    [STAR_NAME]: name,
    [REGION]: region,
  };
}
const data = [];
// Main sequence: diagonal band from hot/luminous down to cool/dim, scattered 0.3 dex around its ridge
for (let i = 0; i < 130; i++) {
  const logTemp = uniform(Math.log10(2600), Math.log10(37000));
  data.push(star("Main sequence", logTemp, ridgeLogLum(MAIN_SEQUENCE_RIDGE, logTemp) + uniform(-0.3, 0.3)));
}
// Red giants: cool surfaces but far more luminous than the main sequence
for (let i = 0; i < 30; i++) {
  data.push(star("Red giants", uniform(Math.log10(3500), Math.log10(5000)), uniform(1, 3)));
}
// Supergiants: wide temperature range, extreme luminosity
for (let i = 0; i < 16; i++) {
  data.push(star("Supergiants", uniform(Math.log10(3200), Math.log10(24000)), uniform(4, 5.85)));
}
// White dwarfs: hot surfaces but tiny, so very faint
for (let i = 0; i < 26; i++) {
  const logTemp = uniform(Math.log10(10000), Math.log10(20000));
  data.push(star("White dwarfs", logTemp, ridgeLogLum(WHITE_DWARF_RIDGE, logTemp) + uniform(-0.15, 0.15)));
}
// The Sun, the reference point
data.push(star("Main sequence", Math.log10(5778), 0, SUN_NAME));

// Plot: reads only data and the constants above
const stars = data.filter((d) => Number.isFinite(d[TEMPERATURE]) && Number.isFinite(d[LUMINOSITY]) && d[TEMPERATURE] > 0 && d[LUMINOSITY] > 0);
const temps = stars.map((d) => d[TEMPERATURE]);
const lums = stars.map((d) => d[LUMINOSITY]);

// Axis limits come from the data: a little outside the stars on x, whole decades on y
const xMin = Math.min(...temps) * 0.92;
const xMax = Math.max(...temps) * 1.08;
const yMin = Math.pow(10, Math.floor(Math.log10(Math.min(...lums))));
const yMax = Math.pow(10, Math.ceil(Math.log10(Math.max(...lums))));
const TEMP_TICKS = [1000, 2000, 3000, 5000, 7000, 10000, 20000, 30000, 50000, 100000].filter((v) => v >= xMin && v <= xMax);

// One series per spectral type, in the conventional hot-to-cool order
const presentTypes = [...new Set(stars.map((d) => d[SPECTRAL_TYPE]))];
const types = [...SPEC_ORDER.filter((s) => presentTypes.includes(s)), ...presentTypes.filter((s) => !SPEC_ORDER.includes(s))];
const typeColor = (type, i) => SPEC_COLOR[type] ?? t.palette[i % t.palette.length];
const toPoint = (d) => [d[TEMPERATURE], d[LUMINOSITY]];

const seriesByType = types.map((type, i) => ({
  name: type,
  type: "scatter",
  symbolSize: 12,
  itemStyle: {
    color: typeColor(type, i),
    opacity: 0.7,
    // F's yellow-green is pale on the light page: a thin soft-ink rim keeps it distinct
    borderColor: RIMMED_TYPES.includes(type) ? t.inkSoft : "transparent",
    borderWidth: RIMMED_TYPES.includes(type) ? 0.8 : 0,
  },
  data: stars.filter((d) => d[SPECTRAL_TYPE] === type && d[STAR_NAME] !== SUN_NAME).map(toPoint),
}));

// The Sun as a distinct reference point
const sunSeries = {
  name: SUN_NAME,
  type: "scatter",
  symbol: "diamond",
  symbolSize: 24,
  itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 1.5 },
  label: { show: true, formatter: SUN_NAME, position: "top", color: t.ink, fontSize: 15 },
  data: stars.filter((d) => d[STAR_NAME] === SUN_NAME).map(toPoint),
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "scatter-hr-diagram · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) =>
      p.seriesName === SUN_NAME
        ? p.seriesName
        : `${p.seriesName}-type<br/>T: ${Math.round(p.value[0])} K<br/>L: ${p.value[1].toFixed(4)} L☉`,
  },
  legend: {
    data: [...types, SUN_NAME],
    bottom: 12,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 12,
  },
  grid: { left: 110, right: 70, top: 130, bottom: 150 },
  xAxis: {
    type: "log",
    inverse: true,
    min: xMin,
    max: xMax,
    name: TEMPERATURE,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: TEMP_TICKS,
      formatter: (v) => (v >= 1000 ? `${v / 1000}k` : `${v}`),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "log",
    min: yMin,
    max: yMax,
    name: LUMINOSITY,
    nameLocation: "middle",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toExponential(0) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [...seriesByType, sunSeries],
});

// Captions: region names at their populations, spectral letters at each class's
// geometric-middle temperature; the chart maps data coordinates to pixels
const regions = new Set(stars.map((d) => d[REGION]));
const regionLabels = Object.entries(REGION_CAPTION_AT)
  .filter(([name]) => regions.has(name))
  .map(([name, [temp, lum]]) => {
    const [x, y] = chart.convertToPixel({ gridIndex: 0 }, [temp, lum]);
    return { type: "text", left: x, top: y, style: { text: name, fill: muted, fontSize: 16, fontWeight: 500 } };
  });

const specLabels = SPEC_BOUNDS.map(([type, low], i) => {
  const high = i === 0 ? xMax : SPEC_BOUNDS[i - 1][1];
  const [from, to] = [Math.max(low, xMin), Math.min(high, xMax)];
  return { type, from, to };
})
  .filter(({ type, from, to }) => presentTypes.includes(type) && from < to)
  .map(({ type, from, to }) => ({
    type: "text",
    left: chart.convertToPixel({ xAxisIndex: 0 }, Math.sqrt(from * to)), // geometric mean = middle in log space
    top: 104,
    style: { text: type, fill: t.inkSoft, fontSize: 14, fontWeight: 500, align: "center" },
  }));

chart.setOption({ graphic: [...regionLabels, ...specLabels] });
