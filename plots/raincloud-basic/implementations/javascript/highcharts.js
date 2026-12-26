// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Age class"; // role: category
const JUMP = "Long jump distance (m)"; // role: value

// Seeded generator so the sample is identical on every render
function makeLcg(seed) {
  let state = seed >>> 0;
  return function random() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const random = makeLcg(42);

// Standard normal draw via Box-Muller
function randomNormal(mean, std) {
  const u1 = Math.max(random(), 1e-9);
  const u2 = random();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
}

// Data: best jump of each athlete at a youth meeting (invented), one object per athlete
const data = [
  { name: "Under 12", n: 120, modes: [{ share: 1, mean: 3.4, std: 0.35 }] },
  { name: "Under 14", n: 90, modes: [{ share: 1, mean: 4.0, std: 0.4 }] },
  { name: "Under 16", n: 70, modes: [{ share: 1, mean: 4.9, std: 0.45 }] },
  // Under 18: two humps, a broad group near 5.0 m and a stronger one near 6.3 m
  {
    name: "Under 18",
    n: 60,
    modes: [
      { share: 0.55, mean: 5.0, std: 0.4 },
      { share: 0.45, mean: 6.3, std: 0.4 },
    ],
  },
].flatMap((g) =>
  Array.from({ length: g.n }, () => {
    const pick = random();
    let acc = 0;
    const mode = g.modes.find((m) => pick < (acc += m.share)) ?? g.modes[g.modes.length - 1];
    return { [GROUP]: g.name, [JUMP]: Math.round(randomNormal(mode.mean, mode.std) * 100) / 100 };
  }),
);

// Plot: reads only data and the constants above
function quantile(sortedValues, q) {
  const pos = (sortedValues.length - 1) * q;
  const base = Math.floor(pos);
  const rest = pos - base;
  return sortedValues[base + 1] !== undefined
    ? sortedValues[base] + rest * (sortedValues[base + 1] - sortedValues[base])
    : sortedValues[base];
}

// Color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("")
  );
};

const CLOUD_HEIGHT = 0.32;
const RAIN_CENTER = 0.2;
const RAIN_JITTER = 0.08;
const BOX_HALF_HEIGHT = 0.08;
const CAP_HALF_HEIGHT = BOX_HALF_HEIGHT * 0.5;

const allValues = data.map((d) => d[JUMP]).filter((v) => v != null);
const AXIS_STEP = 0.5;
const axisMin = Math.floor(Math.min(...allValues) / AXIS_STEP) * AXIS_STEP;
const axisMax = Math.ceil(Math.max(...allValues) / AXIS_STEP) * AXIS_STEP;

const groups = [...new Set(data.map((d) => d[GROUP]))];

const series = groups.flatMap((name, row) => {
  const values = data
    .filter((d) => d[GROUP] === name && d[JUMP] != null)
    .map((d) => d[JUMP])
    .sort((a, b) => a - b);
  const color = rampAt(t.seqMarks, row / Math.max(1, groups.length - 1));

  // Box statistics
  const q1 = quantile(values, 0.25);
  const median = quantile(values, 0.5);
  const q3 = quantile(values, 0.75);
  const fenceLow = q1 - 1.5 * (q3 - q1);
  const fenceHigh = q3 + 1.5 * (q3 - q1);
  const inside = values.filter((v) => v >= fenceLow && v <= fenceHigh);
  const whiskerLow = inside[0];
  const whiskerHigh = inside[inside.length - 1];

  // Cloud: Gaussian kernel density, drawn as the upper half only
  const mean = values.reduce((sum, v) => sum + v, 0) / values.length;
  const std = Math.sqrt(values.reduce((sum, v) => sum + (v - mean) ** 2, 0) / values.length);
  const bandwidth = 0.9 * Math.min(std, (q3 - q1) / 1.34) * values.length ** -0.2;
  const lo = values[0];
  const hi = values[values.length - 1];
  const steps = 60;
  const grid = Array.from({ length: steps + 1 }, (_, i) => lo + ((hi - lo) * i) / steps);
  const density = grid.map(
    (x) => values.reduce((sum, v) => sum + Math.exp(-0.5 * ((x - v) / bandwidth) ** 2), 0),
  );
  const peak = Math.max(...density);

  const common = { enableMouseTracking: false, showInLegend: false, marker: { enabled: false } };
  const stroke = { color: t.inkSoft, lineWidth: 1.5, zIndex: 3 };
  return [
    {
      ...common,
      type: "area",
      name: `${name} distribution`,
      data: grid.map((x, i) => [x, row + (density[i] / peak) * CLOUD_HEIGHT]),
      threshold: row,
      color,
      fillOpacity: 0.35,
      lineWidth: 1.5,
      zIndex: 1,
    },
    {
      type: "scatter",
      name: `${name} observations`,
      data: values.map((v) => [v, row - RAIN_CENTER + (random() - 0.5) * 2 * RAIN_JITTER]),
      color,
      opacity: 0.7,
      marker: { radius: 3.5, symbol: "circle", lineWidth: 0 },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 2,
    },
    {
      // Page-colored fill so the cloud's foot does not show through the box
      ...common,
      type: "area",
      name: `${name} box fill`,
      data: [[q1, row + BOX_HALF_HEIGHT], [q3, row + BOX_HALF_HEIGHT]],
      threshold: row - BOX_HALF_HEIGHT,
      color: t.pageBg,
      fillOpacity: 1,
      lineWidth: 0,
      zIndex: 3,
    },
    {
      ...common,
      type: "line",
      name: `${name} box`,
      data: [
        [q1, row - BOX_HALF_HEIGHT], [q3, row - BOX_HALF_HEIGHT], [q3, row + BOX_HALF_HEIGHT],
        [q1, row + BOX_HALF_HEIGHT], [q1, row - BOX_HALF_HEIGHT],
      ],
      color,
      lineWidth: 2,
      zIndex: 4,
    },
    {
      ...common,
      type: "line",
      name: `${name} median`,
      data: [[median, row - BOX_HALF_HEIGHT], [median, row + BOX_HALF_HEIGHT]],
      color,
      lineWidth: 2.5,
      zIndex: 5,
    },
    {
      // Whiskers with end caps; null breaks the path between segments
      ...common,
      ...stroke,
      type: "line",
      name: `${name} whiskers`,
      data: [
        [whiskerLow, row], [q1, row], null,
        [q3, row], [whiskerHigh, row], null,
        [whiskerLow, row - CAP_HALF_HEIGHT], [whiskerLow, row + CAP_HALF_HEIGHT], null,
        [whiskerHigh, row - CAP_HALF_HEIGHT], [whiskerHigh, row + CAP_HALF_HEIGHT],
      ],
    },
  ];
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "raincloud-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: JUMP, style: { color: t.inkSoft, fontSize: "16px" } },
    min: axisMin,
    max: axisMax,
    tickInterval: AXIS_STEP,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { format: "{value:.1f}", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: null },
    min: -0.5,
    max: groups.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    tickPositions: groups.map((_, row) => row),
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    tickWidth: 1,
    tickLength: 6,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function formatGroupLabel() {
        return groups[this.value] ?? "";
      },
    },
  },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series,
});
