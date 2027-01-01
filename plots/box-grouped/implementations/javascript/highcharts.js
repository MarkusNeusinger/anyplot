// anyplot.ai
// box-grouped: Grouped Box Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Helpers: seeded generator, normal draw, quantile
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function quantile(sorted, q) {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sorted[base + 1] !== undefined
    ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
    : sorted[base];
}

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const LEVEL = "Experience Level"; // role: subcategory
const SCORE = "Productivity Score"; // role: value

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
// Baseline per department, plus a per-level offset and spread: seniority
// raises the median and tightens the spread.
const deptBase = { Engineering: 58, Sales: 66, Support: 60, Operations: 63 };
const levelOffset = { Junior: 0, "Mid-level": 12, Senior: 21 };
const levelStd = { Junior: 10, "Mid-level": 8.5, Senior: 6.5 };
const data = [];
for (const dept of Object.keys(deptBase)) {
  for (const level of Object.keys(levelOffset)) {
    for (let j = 0; j < 45; j++) {
      const raw = randNormal(deptBase[dept] + levelOffset[level], levelStd[level]);
      const score = Math.min(100, Math.max(0, Math.round(raw * 10) / 10)); // index stays within 0-100
      data.push({ [DEPARTMENT]: dept, [LEVEL]: level, [SCORE]: score });
    }
  }
}
// A few realistic outliers: a struggling senior, a standout junior.
data.push({ [DEPARTMENT]: "Engineering", [LEVEL]: "Senior", [SCORE]: 94.2 });
data.push({ [DEPARTMENT]: "Sales", [LEVEL]: "Junior", [SCORE]: 91.5 });
data.push({ [DEPARTMENT]: "Support", [LEVEL]: "Mid-level", [SCORE]: 35.8 });
data.push({ [DEPARTMENT]: "Operations", [LEVEL]: "Senior", [SCORE]: 45.1 });

// Plot: reads only data and the constants above
const departments = [...new Set(data.map((d) => d[DEPARTMENT]))];
const levels = [...new Set(data.map((d) => d[LEVEL]))];

const boxStats = departments.map((dept) =>
  levels.map((level) => {
    const sorted = data
      .filter((d) => d[DEPARTMENT] === dept && d[LEVEL] === level && d[SCORE] != null)
      .map((d) => d[SCORE])
      .sort((a, b) => a - b);
    const q1 = quantile(sorted, 0.25);
    const median = quantile(sorted, 0.5);
    const q3 = quantile(sorted, 0.75);
    const iqr = q3 - q1;
    const lowFence = q1 - 1.5 * iqr;
    const highFence = q3 + 1.5 * iqr;
    const inFence = sorted.filter((v) => v >= lowFence && v <= highFence);
    return {
      q1,
      median,
      q3,
      whiskerLow: Math.min(...inFence),
      whiskerHigh: Math.max(...inFence),
      outliers: sorted.filter((v) => v < lowFence || v > highFence),
    };
  })
);

const allValues = data.map((d) => d[SCORE]).filter((v) => v != null);
const valueRange = Math.max(...allValues) - Math.min(...allValues);
const yPad = valueRange * 0.06;
const yMin = Math.min(...allValues) - yPad;
const yMax = Math.max(...allValues) + yPad;

// Ordered levels: three steps of the Imprint marks ramp, Junior to Senior
const rampStops = t.seqMarks;
function rampColor(pos) {
  let k = 1;
  while (k < rampStops.length - 1 && rampStops[k][0] < pos) k++;
  const [p0, c0] = rampStops[k - 1];
  const [p1, c1] = rampStops[k];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (pos - p0) / (p1 - p0));
}
const levelColors = levels.map((_, k) => rampColor(k / Math.max(1, levels.length - 1)));

// Each box is one stack of column segments: transparent base, cap, whisker,
// lower box, median, upper box, whisker, cap. Heights are value units.
const MED = 0.2; // half thickness of the median line
const CAP = 0.15; // half thickness of a whisker cap
const segments = [
  { id: "base", h: (s) => s.whiskerLow - CAP },
  { id: "cap", h: () => 2 * CAP },
  { id: "whisker", h: (s) => s.q1 - s.whiskerLow - CAP },
  { id: "box", h: (s) => s.median - MED - s.q1 },
  { id: "median", h: () => 2 * MED },
  { id: "box", h: (s) => s.q3 - s.median - MED },
  { id: "whisker", h: (s) => s.whiskerHigh - CAP - s.q3 },
  { id: "cap", h: () => 2 * CAP },
];

const groupPadding = 0.14;
const stackShare = (1 - 2 * groupPadding) / levels.length;

const boxSeries = levels.flatMap((level, k) => {
  const color = levelColors[k];
  const fill = Highcharts.color(color).setOpacity(0.5).get();
  return segments.map((seg, n) => {
    const base = seg.id === "base";
    const line = seg.id === "whisker" || seg.id === "cap";
    return {
      type: "column",
      name: level,
      stack: level,
      stacking: "normal",
      color: base ? "transparent" : seg.id === "median" ? t.ink : line ? color : fill,
      borderColor: color,
      borderWidth: seg.id === "box" ? 2 : 0,
      borderRadius: 0,
      pointWidth: seg.id === "whisker" ? 3 : seg.id === "cap" ? 30 : undefined,
      legendSymbolColor: color,
      showInLegend: n === 3,
      custom: { level: k },
      enableMouseTracking: !base,
      data: boxStats.map((deptStats) => seg.h(deptStats[k])),
    };
  });
});

const outlierSeries = levels.map((level, k) => ({
  type: "scatter",
  name: level,
  showInLegend: false,
  custom: { level: k },
  marker: { symbol: "circle", radius: 6.5, fillColor: t.pageBg, lineColor: levelColors[k], lineWidth: 2 },
  data: boxStats.flatMap((deptStats, i) =>
    deptStats[k].outliers.map((v) => [i + (k - (levels.length - 1) / 2) * stackShare, v])
  ),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "box-grouped · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: departments,
    title: { text: DEPARTMENT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineWidth: 1,
    lineColor: t.grid,
    tickWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    title: { text: SCORE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineWidth: 0,
    tickWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    title: { text: LEVEL, style: { color: t.inkSoft, fontSize: "14px" } },
    // A plain key: a click must not hide the one segment series that carries the entry
    // (that would break a box), and the pointer stays an arrow.
    itemStyle: { color: t.inkSoft, fontSize: "14px", cursor: "default" },
    itemHoverStyle: { color: t.inkSoft },
    events: { itemClick: () => false },
  },
  tooltip: {
    useHTML: true,
    followPointer: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      const level = levels[this.series.options.custom.level];
      if (this.series.type === "scatter") {
        const dept = departments[Math.round(this.x)];
        return `<b>${dept} · ${level}</b><br/>Outlier: ${this.y.toFixed(1)}`;
      }
      const s = boxStats[this.point.index][this.series.options.custom.level];
      return (
        `<b>${departments[this.point.index]} · ${level}</b><br/>` +
        `Median: ${s.median.toFixed(1)}<br/>` +
        `Q1 to Q3: ${s.q1.toFixed(1)} to ${s.q3.toFixed(1)}<br/>` +
        `Whiskers: ${s.whiskerLow.toFixed(1)} to ${s.whiskerHigh.toFixed(1)}`
      );
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false }, inactive: { enabled: false } } },
    column: { groupPadding, pointPadding: 0.06, grouping: true },
  },
  series: [...boxSeries, ...outlierSeries],
});
