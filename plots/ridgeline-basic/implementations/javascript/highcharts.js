// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-07-25

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: group
const TEMPERATURE = "Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// deterministic LCG (Numerical Recipes constants) — no seeded RNG in the browser
let seed = 42;
function nextUniform() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function nextNormal() {
  const u1 = Math.max(nextUniform(), 1e-9);
  const u2 = nextUniform();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const monthlyMeanC = [2, 3, 7, 12, 17, 21, 24, 23, 19, 13, 7, 3];
const monthlyStdC = [4.2, 4.0, 3.6, 3.2, 2.8, 2.5, 2.3, 2.4, 2.7, 3.1, 3.6, 4.1];
const data = monthNames.flatMap((name, i) =>
  Array.from({ length: 200 }, () => ({
    [MONTH]: name,
    [TEMPERATURE]: monthlyMeanC[i] + monthlyStdC[i] * nextNormal(),
  }))
);

// Plot: reads only data and the constants above
const months = [...new Set(data.map((d) => d[MONTH]))];
const monthlySamples = months.map((m) =>
  data.filter((d) => d[MONTH] === m).map((d) => d[TEMPERATURE])
);

// Gaussian KDE, evaluated on a shared temperature grid
function gaussianKDE(samples, xGrid, bandwidth) {
  const norm = 1 / (samples.length * bandwidth * Math.sqrt(2 * Math.PI));
  return xGrid.map((x) => {
    let sum = 0;
    for (const s of samples) {
      const z = (x - s) / bandwidth;
      sum += Math.exp(-0.5 * z * z);
    }
    return sum * norm;
  });
}

const allSamples = monthlySamples.flat();
const xMin = Math.floor(Math.min(...allSamples) - 3);
const xMax = Math.ceil(Math.max(...allSamples) + 3);
const gridPoints = 140;
const xGrid = Array.from({ length: gridPoints },
  (_, i) => xMin + (i / (gridPoints - 1)) * (xMax - xMin));

// Silverman's rule of thumb per group keeps each ridge appropriately smooth
function sampleStd(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  return Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / (values.length - 1));
}
const bandwidths = monthlySamples.map((s) => 1.06 * sampleStd(s) * Math.pow(s.length, -0.2));

// Stack ridges: one baseline offset per month, peaks scaled to overlap
const rowStep = 1;
const ridgeHeight = 1.7; // ~65-70% overlap into the row(s) above
const offsets = months.map((_, i) => i * rowStep);

// Ordered groups run through one Imprint ramp (marks stops), starting at brand green
const rampStart = t.seqMarks.findIndex((s) => s[1].toLowerCase() === t.palette[0].toLowerCase());
const ramp = t.seqMarks.slice(rampStart);
function rampColor(frac) {
  const span = ramp[ramp.length - 1][0] - ramp[0][0];
  const pos = ramp[0][0] + frac * span;
  let k = 0;
  while (k < ramp.length - 2 && pos > ramp[k + 1][0]) k++;
  const f = (pos - ramp[k][0]) / (ramp[k + 1][0] - ramp[k][0]);
  return Highcharts.color(ramp[k][1]).tweenTo(Highcharts.color(ramp[k + 1][1]), f);
}
const ridgeColors = months.map((_, i) => rampColor(i / (months.length - 1)));

const series = months.map((month, i) => {
  const density = gaussianKDE(monthlySamples[i], xGrid, bandwidths[i]);
  const peak = Math.max(...density);
  const offset = offsets[i];
  return {
    name: month,
    color: ridgeColors[i],
    fillColor: ridgeColors[i],
    fillOpacity: 0.92,
    lineWidth: 2,
    threshold: offset,
    data: xGrid.map((x, j) => [x, offset - (density[j] / peak) * ridgeHeight]),
  };
});

// Render back-to-front (last month first) so each ridge's peak tucks
// behind the ridge in the row above it, matching top-down chronological order.
const orderedSeries = series.slice().reverse();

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
    text: "ridgeline-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: TEMPERATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: xMin,
    max: xMax,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: null },
    reversed: true,
    min: -ridgeHeight,
    max: offsets[offsets.length - 1] + rowStep,
    startOnTick: false,
    endOnTick: false,
    tickPositions: offsets,
    gridLineWidth: 0,
    lineWidth: 0,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return months[Math.round(this.value / rowStep)];
      },
    },
  },
  legend: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      marker: { enabled: false, states: { hover: { enabled: false } } },
      enableMouseTracking: false,
    },
    area: { threshold: undefined },
  },
  series: orderedSeries,
});
