// anyplot.ai
// violin-split: Split Violin Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE_GROUP = "Age group"; // role: category
const SLEEP = "Sleep Duration (hours)"; // role: value
const NIGHT = "Night"; // role: split_group

// Data: replace this block with your own records, one object per row
// Nightly sleep duration (hours) by age group, split into weekday vs weekend
// nights. Weekend distributions shift right (later wake times) and widen.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = (mean, std) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  const groups = ["Teens", "Young Adults", "Adults", "Seniors"];
  const nights = [
    { name: "Weekday", means: [7.1, 6.4, 6.8, 6.6], stds: [0.8, 0.75, 0.65, 0.7] },
    { name: "Weekend", means: [8.7, 8.1, 7.3, 6.9], stds: [1.1, 1.05, 0.85, 0.75] },
  ];
  const rows = [];
  for (const night of nights) {
    groups.forEach((group, i) => {
      for (let k = 0; k < 180; k++) {
        rows.push({ [AGE_GROUP]: group, [NIGHT]: night.name, [SLEEP]: Math.max(2, randNormal(night.means[i], night.stds[i])) });
      }
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const CATEGORIES = [...new Set(data.map((d) => d[AGE_GROUP]))];
const NIGHTS = [...new Set(data.map((d) => d[NIGHT]))];
const valuesFor = (night, category) =>
  data.filter((d) => d[NIGHT] === night && d[AGE_GROUP] === category).map((d) => d[SLEEP]);
const weekdayByCategory = CATEGORIES.map((c) => valuesFor(NIGHTS[0], c));
const weekendByCategory = CATEGORIES.map((c) => valuesFor(NIGHTS[1], c));

// --- Stats helpers ------------------------------------------------------------
function quantile(sorted, p) {
  const idx = p * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}
function median(values) {
  return quantile([...values].sort((a, b) => a - b), 0.5);
}
function quartiles(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return { q1: quantile(sorted, 0.25), q3: quantile(sorted, 0.75) };
}

// Each half's KDE is evaluated over its OWN data extent (shortest to longest
// night of the group), so the shape ends where its data ends instead of
// trailing on as a hairline past it.
function kde(values, gridN) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  const std = Math.sqrt(variance);
  const bandwidth = 1.06 * std * Math.pow(values.length, -0.2);
  const localMin = Math.min(...values);
  const localMax = Math.max(...values);
  const points = [];
  for (let i = 0; i <= gridN; i++) {
    const y = localMin + (i / gridN) * (localMax - localMin);
    let sum = 0;
    for (const v of values) {
      const u = (y - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    points.push({ y, density: sum / (values.length * bandwidth * Math.sqrt(2 * Math.PI)) });
  }
  return { points, localMin, localMax };
}

const kdeWeekday = weekdayByCategory.map((vals) => kde(vals, 120));
const kdeWeekend = weekendByCategory.map((vals) => kde(vals, 120));
const medianWeekday = weekdayByCategory.map(median);
const medianWeekend = weekendByCategory.map(median);
const quartilesWeekday = weekdayByCategory.map(quartiles);
const quartilesWeekend = weekendByCategory.map(quartiles);

// Axis range: the data extent rounded out to whole 2-hour steps, so every
// tick label sits on the same even grid.
const AXIS_STEP = 2;
const allValues = weekdayByCategory.flat().concat(weekendByCategory.flat());
const axisMin = Math.floor(Math.min(...allValues) / AXIS_STEP) * AXIS_STEP;
const axisMax = Math.ceil(Math.max(...allValues) / AXIS_STEP) * AXIS_STEP;

// --- Init -----------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Custom renderers -------------------------------------------------------
function halfShape(idx, points, side, api) {
  const maxDensity = Math.max(...points.map((p) => p.density));
  const bandWidth = api.size([1, 0])[0];
  const halfWidthPx = bandWidth * 0.38;
  const sign = side === "left" ? -1 : 1;

  const curve = points.map((p) => {
    const [x, y] = api.coord([idx, p.y]);
    return [x + sign * halfWidthPx * (p.density / maxDensity), y];
  });
  const spine = points
    .slice()
    .reverse()
    .map((p) => {
      const [x, y] = api.coord([idx, p.y]);
      return [x, y];
    });
  return curve.concat(spine);
}

function quantileTick(idx, value, side, api, { widthFactor, lineWidth, opacity }) {
  const bandWidth = api.size([1, 0])[0];
  const tickWidthPx = bandWidth * widthFactor;
  const sign = side === "left" ? -1 : 1;
  const [cx, cy] = api.coord([idx, value]);
  return {
    type: "line",
    shape: { x1: cx, y1: cy, x2: cx + sign * tickWidthPx, y2: cy },
    style: { stroke: t.ink, lineWidth, opacity },
  };
}

// Median tick is bold and full-width; the Q1/Q3 ticks are thinner and
// shorter so the eye still lands on the median first while the quartile
// spread is available as a secondary read (spec: "consider adding inner
// box plot or quartile markers").
function distributionTicks(idx, med, q, side, api) {
  return [
    quantileTick(idx, q.q1, side, api, { widthFactor: 0.2, lineWidth: 1.5, opacity: 0.55 }),
    quantileTick(idx, q.q3, side, api, { widthFactor: 0.2, lineWidth: 1.5, opacity: 0.55 }),
    quantileTick(idx, med, side, api, { widthFactor: 0.34, lineWidth: 2.5, opacity: 0.85 }),
  ];
}

function renderWeekdayHalf(params, api) {
  const idx = api.value(0);
  const polygon = {
    type: "polygon",
    shape: { points: halfShape(idx, kdeWeekday[idx].points, "left", api) },
    style: { fill: t.palette[0], opacity: 0.78, stroke: t.palette[0], lineWidth: 2 },
  };
  const ticks = distributionTicks(idx, medianWeekday[idx], quartilesWeekday[idx], "left", api);
  return { type: "group", children: [polygon, ...ticks] };
}

function renderWeekendHalf(params, api) {
  const idx = api.value(0);
  const polygon = {
    type: "polygon",
    shape: { points: halfShape(idx, kdeWeekend[idx].points, "right", api) },
    style: { fill: t.palette[1], opacity: 0.78, stroke: t.palette[1], lineWidth: 2 },
  };
  const ticks = distributionTicks(idx, medianWeekend[idx], quartilesWeekend[idx], "right", api);
  return { type: "group", children: [polygon, ...ticks] };
}

// --- Option -------------------------------------------------------------------
const title = "Sleep Duration: Weekday vs Weekend · violin-split · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 17, fontWeight: 500 },
  },
  legend: {
    data: NIGHTS,
    top: 78,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 15 },
    icon: "roundRect",
    itemWidth: 18,
    itemHeight: 12,
    itemGap: 28,
    borderRadius: 4,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      const weekday = p.seriesIndex === 0;
      const q = (weekday ? quartilesWeekday : quartilesWeekend)[p.dataIndex];
      const med = (weekday ? medianWeekday : medianWeekend)[p.dataIndex];
      const n = (weekday ? weekdayByCategory : weekendByCategory)[p.dataIndex].length;
      return `<b>${CATEGORIES[p.dataIndex]} · ${p.seriesName}</b><br/>Median: ${med.toFixed(1)} h<br/>Quartiles: ${q.q1.toFixed(1)}–${q.q3.toFixed(1)} h<br/>Nights: ${n}`;
    },
  },
  grid: { left: 110, right: 80, top: 150, bottom: 90 },
  xAxis: {
    type: "category",
    data: CATEGORIES,
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SLEEP,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: axisMin,
    max: axisMax,
    interval: AXIS_STEP,
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "custom",
      name: NIGHTS[0],
      renderItem: renderWeekdayHalf,
      data: CATEGORIES.map((_, idx) => idx),
      encode: { x: 0 },
      itemStyle: { color: t.palette[0] },
      z: 2,
      emphasis: { disabled: true },
    },
    {
      type: "custom",
      name: NIGHTS[1],
      renderItem: renderWeekendHalf,
      data: CATEGORIES.map((_, idx) => idx),
      encode: { x: 0 },
      itemStyle: { color: t.palette[1] },
      z: 2,
      emphasis: { disabled: true },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
