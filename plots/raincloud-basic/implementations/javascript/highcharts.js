// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Dose group"; // role: category
const REACTION = "Reaction Time (ms)"; // role: value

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

// Data: replace this block with your own records, one object per row
const data = [
  // Placebo carries a few attention-lapse (slow) and anticipatory (fast) trials
  { name: "Placebo", mean: 430, std: 50, n: 136, extra: [138, 148, 612, 628] },
  { name: "Low Dose", mean: 400, std: 50, n: 140, extra: [] },
  { name: "Medium Dose", mean: 360, std: 48, n: 140, extra: [] },
  // High Dose: ~18% non-responders stay near the placebo level (bimodal)
  { name: "High Dose", mean: 305, std: 40, n: 140, extra: [], mixture: { weight: 0.18, mean: 415, std: 35 } },
].flatMap((g) =>
  Array.from({ length: g.n }, () => {
    const useMix = g.mixture && random() < g.mixture.weight;
    const raw = useMix ? randomNormal(g.mixture.mean, g.mixture.std) : randomNormal(g.mean, g.std);
    return Math.max(120, raw);
  })
    .concat(g.extra)
    .map((v) => ({ [GROUP]: g.name, [REACTION]: v })),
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

const CLOUD_HEIGHT = 0.32;
const RAIN_CENTER = 0.2;
const RAIN_JITTER = 0.08;
const BOX_HALF_HEIGHT = 0.08;
const CAP_HALF_HEIGHT = BOX_HALF_HEIGHT * 0.5;

const groups = [...new Set(data.map((d) => d[GROUP]))];

const series = groups.flatMap((name, row) => {
  const values = data
    .filter((d) => d[GROUP] === name && d[REACTION] != null)
    .map((d) => d[REACTION])
    .sort((a, b) => a - b);
  const color = t.palette[row % t.palette.length];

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
  const lo = values[0] - 2 * bandwidth;
  const hi = values[values.length - 1] + 2 * bandwidth;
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
      opacity: 0.5,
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
    title: { text: REACTION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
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
