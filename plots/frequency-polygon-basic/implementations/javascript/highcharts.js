// anyplot.ai
// frequency-polygon-basic: Frequency Polygon for Distribution Comparison
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Dose group"; // role: group
const RT = "Reaction Time (ms)"; // role: values
const FREQ = "Frequency";

// Fixed-seed LCG: the browser has no seeded RNG.
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const lcg = makeLcg(42);
const randNormal = (mean, sd) => {
  const u1 = 1 - lcg();
  const u2 = lcg();
  return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const data = [
  { name: "Placebo", mean: 620, sd: 90 },
  { name: "Low dose", mean: 540, sd: 80 },
  { name: "High dose", mean: 470, sd: 70 },
].flatMap((g) =>
  Array.from({ length: 400 }, () => ({ [GROUP]: g.name, [RT]: Math.round(randNormal(g.mean, g.sd)) })),
);

// Plot: reads only data and the constants above
const BIN_WIDTH = 40;
const groups = [...new Set(data.map((d) => d[GROUP]))];
const values = data.map((d) => d[RT]).filter((v) => v != null);
// Shared bin edges across all groups so the polygons compare fairly.
const binMin = Math.floor(Math.min(...values) / BIN_WIDTH) * BIN_WIDTH;
const binMax = Math.ceil(Math.max(...values) / BIN_WIDTH) * BIN_WIDTH;
const binCount = Math.max(1, Math.round((binMax - binMin) / BIN_WIDTH));
const binMidpoints = Array.from({ length: binCount }, (_, i) => binMin + (i + 0.5) * BIN_WIDTH);

function frequencyPolygon(group) {
  const counts = new Array(binCount).fill(0);
  for (const d of data) {
    if (d[GROUP] !== group || d[RT] == null) continue;
    const bin = Math.min(binCount - 1, Math.floor((d[RT] - binMin) / BIN_WIDTH));
    counts[bin] += 1;
  }
  // Extend the polygon to zero at both ends by padding one empty bin on each side.
  const xs = [binMidpoints[0] - BIN_WIDTH, ...binMidpoints, binMidpoints[binCount - 1] + BIN_WIDTH];
  const ys = [0, ...counts, 0];
  return xs.map((x, i) => [x, ys[i]]);
}

// Redundant color+style encoding keeps overlapping groups distinguishable by stroke alone.
const DASH_STYLES = ["Solid", "ShortDash", "ShortDot", "DashDot", "LongDash"];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "frequency-polygon-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: RT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    min: binMin - BIN_WIDTH,
    max: binMax + BIN_WIDTH,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: FREQ, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    gridLineColor: t.grid,
    min: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    area: { marker: { enabled: true, radius: 4 }, lineWidth: 3, fillOpacity: 0.08 },
  },
  tooltip: { enabled: false },
  series: groups.map((g, i) => ({
    name: g,
    data: frequencyPolygon(g),
    color: t.palette[i % t.palette.length],
    dashStyle: DASH_STYLES[i % DASH_STYLES.length],
    marker: { enabled: true, radius: 4, symbol: "circle", fillColor: t.palette[i % t.palette.length], lineWidth: 0 },
  })),
});
