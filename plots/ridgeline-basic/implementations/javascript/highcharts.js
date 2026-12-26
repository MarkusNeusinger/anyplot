// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ACTIVITY = "Activity"; // role: group
const TIME = "Time of day (h)"; // role: value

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
// Invented survey: when people start each activity; peaks are [mean, sd, weight] in hours,
// tail is the mean of an exponential delay that gives most activities a late tail
const activities = [
  { name: "Getting up", peaks: [[6.5, 0.4, 1]], tail: 0.5, n: 290 },
  { name: "Sport", peaks: [[8, 0.5, 0.4], [20, 0.8, 0.6]], tail: 0, n: 130 },
  { name: "Breakfast", peaks: [[7.5, 0.4, 1]], tail: 0.4, n: 270 },
  { name: "Way to work", peaks: [[8, 0.4, 1]], tail: 0.35, n: 250 },
  { name: "Coffee break", peaks: [[10, 0.5, 1]], tail: 0.6, n: 200 },
  { name: "Groceries", peaks: [[10.5, 0.7, 0.45], [15.5, 0.9, 0.55]], tail: 0.7, n: 180 },
  { name: "Lunch", peaks: [[12.5, 0.45, 1]], tail: 0.5, n: 260 },
  { name: "Way home", peaks: [[17, 0.6, 1]], tail: 0.5, n: 230 },
  { name: "Evening meal", peaks: [[18.5, 0.5, 1]], tail: 0.45, n: 270 },
  { name: "Television", peaks: [[21, 0.7, 1]], tail: 0.25, n: 220 },
];
function drawHour(act) {
  let pick = nextUniform();
  let peak = act.peaks[act.peaks.length - 1];
  for (const p of act.peaks) {
    if (pick < p[2]) { peak = p; break; }
    pick -= p[2];
  }
  while (true) {
    const tail = act.tail * -Math.log(Math.max(nextUniform(), 1e-9));
    const hour = peak[0] + peak[1] * nextNormal() + tail;
    if (hour >= 0 && hour <= 23.9) return Math.round(hour * 100) / 100;
  }
}
const data = activities.flatMap((act) =>
  Array.from({ length: act.n }, () => ({ [ACTIVITY]: act.name, [TIME]: drawHour(act) }))
);

// Plot: reads only data and the constants above
function median(values) {
  const s = values.slice().sort((a, b) => a - b);
  const mid = s.length >> 1;
  return s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
}
const rows = data.filter((d) => d[TIME] != null && d[ACTIVITY] != null);
const groups = [...new Set(rows.map((d) => d[ACTIVITY]))]
  .map((name) => {
    const values = rows.filter((d) => d[ACTIVITY] === name).map((d) => d[TIME]);
    return { name, values, median: median(values) };
  })
  .sort((a, b) => a.median - b.median); // earliest median on top

// Gaussian KDE with one bandwidth for all groups, so heights share one density scale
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

const allValues = rows.map((d) => d[TIME]);
const lowest = Math.min(...allValues);
const highest = Math.max(...allValues);
const bandwidth = 0.02 * Math.max(highest - lowest, 1e-9);
const tallestSpacings = 2.4; // height of the tallest ridge, in baseline spacings
const rowStep = 1;

// Each ridge runs from its own lowest to its own highest value
const densities = groups.map((g) => {
  const lo = Math.min(...g.values);
  const hi = Math.max(lo + 0.01, ...g.values);
  const steps = 160;
  const xs = Array.from({ length: steps }, (_, j) => lo + (j / (steps - 1)) * (hi - lo));
  return { xs, ys: gaussianKDE(g.values, xs, bandwidth) };
});
const densityScale = tallestSpacings / Math.max(...densities.flatMap((d) => d.ys));
const tops = densities.map((d, i) => i * rowStep - Math.max(...d.ys) * densityScale);
const offsets = groups.map((_, i) => i * rowStep);

// A ridge's color follows its median time of day along one Imprint ramp (marks stops),
// starting at brand green, so an activity keeps its color in any table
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

// Lower ridges lie in front of the ones above: opaque fill, outline in the page color
const series = groups.map((g, i) => {
  const color = rampColor(Math.min(g.median / 24, 1));
  return {
    name: g.name,
    color: t.pageBg,
    fillColor: color,
    fillOpacity: 1,
    lineWidth: 3,
    threshold: offsets[i],
    zIndex: i,
    data: densities[i].xs.map((x, j) => [x, offsets[i] - densities[i].ys[j] * densityScale]),
  };
});

// Time axis in hours, labelled every 2 h, never past 24:00
const xMin = Math.max(0, Math.floor(lowest / 2) * 2);
const xMax = Math.min(24, Math.ceil(highest / 2) * 2);
const xTicks = Array.from({ length: Math.floor((xMax - xMin) / 2) + 1 }, (_, k) => xMin + 2 * k);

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
    title: { text: TIME, style: { color: t.inkSoft, fontSize: "16px" } },
    min: xMin,
    max: xMax,
    tickPositions: xTicks,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return String(this.value).padStart(2, "0") + ":00";
      },
    },
  },
  yAxis: {
    title: { text: ACTIVITY, style: { color: t.inkSoft, fontSize: "16px" } },
    reversed: true,
    min: Math.min(...tops) - 0.1,
    max: offsets[offsets.length - 1] + 0.2,
    startOnTick: false,
    endOnTick: false,
    tickPositions: offsets,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    lineWidth: 0,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return groups[Math.round(this.value / rowStep)].name;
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
  series,
});
