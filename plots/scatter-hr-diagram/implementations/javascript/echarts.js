// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const muted = t.theme === "dark" ? "#A8A79F" : "#6B6A63"; // theme-adaptive neutral (Imprint anchor, not exposed via tokens)

// Constants
// Conventional spectral classes, hottest first, with the lower temperature bound (K) of each class
const SPEC_CLASSES = [
  ["O", 30000],
  ["B", 10000],
  ["A", 7500],
  ["F", 6000],
  ["G", 5200],
  ["K", 3700],
  ["M", 0],
];
const SPEC_ORDER = SPEC_CLASSES.map(([type]) => type);
// Pixel offset of each region caption from the centre of its stars (layout only)
const REGION_OFFSET = {
  "Main sequence": [0, 52],
  "Red giants": [0, -135],
  "Supergiants": [0, 78],
  "White dwarfs": [0, -58],
};
const GRID = { left: 110, top: 130, right: 70, bottom: 150 };

function spectralType(temp) {
  return SPEC_CLASSES.find(([, low]) => temp >= low)[0];
}

// Columns: set these to your data's column names
const TEMPERATURE = "Surface Temperature (K)"; // role: temperature
const LUMINOSITY = "Luminosity (L☉)"; // role: luminosity
const SPECTRAL = "Spectral type"; // role: spectral_type
const STAR = "Star name"; // role: star_name
const REGION = "Region"; // role: region

// Data: replace this block with your own records, one object per star
// (a named star is drawn as a reference marker; every other row has a null name)
let seed = 42; // small LCG, the browser has no seeded Math.random
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function uniform(min, max) {
  return min + rand() * (max - min);
}
const data = [];
function addStars(count, region, logTempRange, logLumFor) {
  for (let i = 0; i < count; i++) {
    const logTemp = uniform(...logTempRange);
    const logLum = logLumFor(logTemp);
    const temp = Math.pow(10, logTemp);
    data.push({
      [TEMPERATURE]: temp,
      [LUMINOSITY]: Math.pow(10, logLum),
      [SPECTRAL]: spectralType(temp),
      [STAR]: null,
      [REGION]: region,
    });
  }
}
// Main sequence: diagonal band from hot/luminous down to cool/dim.
addStars(130, "Main sequence", [3.3, 4.55], (logTemp) => 3.6 * (logTemp - Math.log10(5778)) + uniform(-0.35, 0.35));
// Red giants: cool surfaces but far more luminous than the main sequence.
addStars(30, "Red giants", [Math.log10(3500), Math.log10(5000)], () => uniform(1, 3));
// Supergiants: wide temperature range, extreme luminosity.
addStars(16, "Supergiants", [Math.log10(3200), Math.log10(24000)], () => uniform(4, 5.85));
// White dwarfs: hot surfaces but tiny, so very faint.
addStars(26, "White dwarfs", [Math.log10(8000), Math.log10(40000)], () => uniform(-3.85, -2));
// The Sun, the reference point on the main sequence
data.push({ [TEMPERATURE]: 5778, [LUMINOSITY]: 1, [SPECTRAL]: "G", [STAR]: "Sun", [REGION]: "Main sequence" });

// Plot: reads only data and the constants above
const named = data.filter((d) => d[STAR] != null);
const stars = data.filter((d) => d[STAR] == null);
const regions = [...new Set(stars.map((d) => d[REGION]))];
const mean = (values) => values.reduce((a, b) => a + b, 0) / values.length;

// Axis limits from the data: x a little outside the temperatures, y out to whole decades
const temps = data.map((d) => d[TEMPERATURE]);
const lums = data.map((d) => d[LUMINOSITY]);
const xMin = Math.min(...temps) * 0.9;
const xMax = Math.max(...temps) * 1.1;
const yMin = Math.pow(10, Math.floor(Math.log10(Math.min(...lums))));
const yMax = Math.pow(10, Math.ceil(Math.log10(Math.max(...lums))));
const X_DOMAIN = [Math.log10(xMin), Math.log10(xMax)];
const Y_DOMAIN = [Math.log10(yMin), Math.log10(yMax)];

// Pixel position of a data point inside the grid (the x axis is inverse: hot stars sit on the left)
const MOUNT = window.ANYPLOT_SIZE;
function pixelPos(temp, lum) {
  const plotW = MOUNT.width - GRID.left - GRID.right;
  const plotH = MOUNT.height - GRID.top - GRID.bottom;
  const fracX = (Math.log10(temp) - X_DOMAIN[0]) / (X_DOMAIN[1] - X_DOMAIN[0]);
  const fracY = (Math.log10(lum) - Y_DOMAIN[0]) / (Y_DOMAIN[1] - Y_DOMAIN[0]);
  return { left: GRID.left + (1 - fracX) * plotW, top: GRID.top + (1 - fracY) * plotH };
}

// Colors by spectral type, following the conventional stellar palette
// (blue-hot O/B -> near-white A -> yellow F/G -> orange K -> red-cool M).
// AMBER_PALE is t.amber lightened toward white: F-type stars are white-yellow,
// one shade paler than G's amber, so the two stay in the same yellow family
// (per the domain-color semantic exception) while remaining distinguishable.
const AMBER_PALE = "#EDE4B8";
const SPEC_COLOR = [t.palette[2], t.palette[5], muted, AMBER_PALE, t.amber, t.palette[3], t.palette[4]];

const seriesByType = SPEC_ORDER.map((type, i) => ({
  name: type,
  type: "scatter",
  symbolSize: 12,
  itemStyle: { color: SPEC_COLOR[i], opacity: 0.7 },
  data: stars.filter((d) => d[SPECTRAL] === type).map((d) => [d[TEMPERATURE], d[LUMINOSITY]]),
}));

// Named stars (the Sun) as distinct reference markers
const namedSeries = named.map((d) => ({
  name: d[STAR],
  type: "scatter",
  symbol: "diamond",
  symbolSize: 24,
  itemStyle: { color: t.palette[0], borderColor: t.ink, borderWidth: 1.5 },
  label: { show: true, formatter: d[STAR], position: "top", color: t.ink, fontSize: 15 },
  data: [[d[TEMPERATURE], d[LUMINOSITY]]],
}));

// Region captions at the centre of each population (geometric mean), nudged into open space.
// Placed with the graphic component: markPoint text does not survive a log-scaled inverse axis reliably.
const regionLabels = regions.map((region) => {
  const members = stars.filter((d) => d[REGION] === region);
  const centre = pixelPos(
    Math.pow(10, mean(members.map((d) => Math.log10(d[TEMPERATURE])))),
    Math.pow(10, mean(members.map((d) => Math.log10(d[LUMINOSITY])))),
  );
  const [dx, dy] = REGION_OFFSET[region] ?? [0, -50];
  return {
    type: "text",
    left: centre.left + dx,
    top: centre.top + dy,
    style: { text: region, fill: muted, fontSize: 16, fontWeight: 500, align: "center", verticalAlign: "middle" },
  };
});

// Spectral-class letters along the top, each at the geometric middle of its temperature range
const specLabels = SPEC_CLASSES.map(([type, low], i) => {
  const high = i === 0 ? xMax : SPEC_CLASSES[i - 1][1];
  const from = Math.max(low, xMin);
  const to = Math.min(high, xMax);
  return {
    type: "text",
    left: pixelPos(Math.sqrt(from * to), yMin).left,
    top: GRID.top - 26,
    style: { text: type, fill: t.inkSoft, fontSize: 14, fontWeight: 500, align: "center" },
  };
});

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
      named.some((d) => d[STAR] === p.seriesName)
        ? p.seriesName
        : `${p.seriesName}-type<br/>T: ${Math.round(p.value[0])} K<br/>L: ${p.value[1].toFixed(4)} L☉`,
  },
  legend: {
    data: [...SPEC_ORDER, ...named.map((d) => d[STAR])],
    bottom: 12,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 12,
  },
  grid: GRID,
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
      formatter: (v) => (v >= 1000 ? `${Math.round(v / 1000)}k` : `${v}`),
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
  series: [...seriesByType, ...namedSeries],
  graphic: [...regionLabels, ...specLabels],
});
