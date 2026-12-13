// anyplot.ai
// andrews-curves: Andrews Curves for Multivariate Data
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPECIES = "Species"; // role: category
const VARIABLES = [
  "Sepal length (cm)",
  "Sepal width (cm)",
  "Petal length (cm)",
  "Petal width (cm)",
  "Sepal area (cm²)",
  "Petal area (cm²)",
]; // role: variable_

// Constants
const T_STEPS = 120; // samples per curve along t in [-π, π]

// Data: replace this block with your own records, one object per row
// Synthetic iris-like measurements generated with a fixed-seed PRNG.
function mulberry32(seed) {
  let a = seed;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let z = Math.imul(a ^ (a >>> 15), 1 | a);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = mulberry32(42);
function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const clusters = [
  { name: "setosa", means: [5.0, 3.4, 1.5, 0.25], stds: [0.35, 0.38, 0.17, 0.11] },
  { name: "versicolor", means: [5.9, 2.8, 4.3, 1.3], stds: [0.52, 0.31, 0.47, 0.2] },
  { name: "virginica", means: [6.6, 3.0, 5.6, 2.0], stds: [0.64, 0.32, 0.55, 0.27] },
];
const data = clusters.flatMap((cluster) =>
  Array.from({ length: 15 }, () => {
    const [sl, sw, pl, pw] = cluster.means.map((mean, j) => mean + randNormal() * cluster.stds[j]);
    const values = [sl, sw, pl, pw, sl * sw, pl * pw];
    return { [SPECIES]: cluster.name, ...Object.fromEntries(VARIABLES.map((v, j) => [v, values[j]])) };
  })
);

// Plot: reads only data and the constants above
const species = [...new Set(data.map((d) => d[SPECIES]))];
const categoryColors = Object.fromEntries(species.map((name, i) => [name, t.palette[i]]));

// Standardize each variable (z-score) so no single variable dominates the curve
const dimStats = VARIABLES.map((v) => {
  const values = data.map((d) => d[v]).filter((x) => x != null);
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  return { mean, std: Math.sqrt(variance) || 1 };
});
const observations = data.map((d) => ({
  category: d[SPECIES],
  z: VARIABLES.map((v, j) => (d[v] == null ? 0 : (d[v] - dimStats[j].mean) / dimStats[j].std)),
}));

// Andrews curve: f(t) = z1/sqrt(2) + z2 sin(t) + z3 cos(t) + z4 sin(2t) + ...
function andrewsCurve(z, tv) {
  let value = z[0] / Math.SQRT2;
  for (let k = 1; k < z.length; k++) {
    const harmonic = Math.ceil(k / 2);
    value += k % 2 === 1 ? z[k] * Math.sin(harmonic * tv) : z[k] * Math.cos(harmonic * tv);
  }
  return value;
}

const tValues = Array.from({ length: T_STEPS + 1 }, (_, i) => -Math.PI + (2 * Math.PI * i) / T_STEPS);

// Mark, per species, the curve closest to its cluster centroid (in z-space) as
// the representative curve, drawn bolder and more opaque amid the overplot.
species.forEach((name) => {
  const members = observations.filter((o) => o.category === name);
  const centroid = members[0].z.map((_, j) => members.reduce((sum, o) => sum + o.z[j], 0) / members.length);
  let closest = members[0];
  let closestDist = Infinity;
  members.forEach((o) => {
    const dist = Math.sqrt(o.z.reduce((sum, v, j) => sum + (v - centroid[j]) ** 2, 0));
    if (dist < closestDist) {
      closestDist = dist;
      closest = o;
    }
  });
  closest.isRepresentative = true;
});

// Draw representative curves last so they sit on top of the dense overplot.
const orderedObservations = [...observations].sort((a, b) => (a.isRepresentative ? 1 : 0) - (b.isRepresentative ? 1 : 0));

const series = orderedObservations.map((o) => ({
  name: o.category,
  type: "line",
  data: tValues.map((tv) => [tv, andrewsCurve(o.z, tv)]),
  showSymbol: false,
  lineStyle: o.isRepresentative
    ? { color: categoryColors[o.category], width: 3.2, opacity: 0.95 }
    : { color: categoryColors[o.category], width: 1.6, opacity: 0.42 },
  itemStyle: { color: categoryColors[o.category] },
  z: o.isRepresentative ? 3 : 1,
  emphasis: { disabled: true },
}));

// y limits hug the computed curves: whole units just outside their extent
const allValues = observations.flatMap((o) => tValues.map((tv) => andrewsCurve(o.z, tv)));
const yMin = Math.floor(Math.min(...allValues));
const yMax = Math.ceil(Math.max(...allValues));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Iris Species Clustering · andrews-curves · javascript · echarts · anyplot.ai",
    subtext: "Bold curve: the observation nearest each species' centroid",
    left: "center",
    top: 24,
    itemGap: 12,
    textStyle: { color: t.ink, fontSize: 19, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    data: species,
    top: 100,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 24,
    itemHeight: 4,
  },
  grid: { left: 100, right: 70, top: 170, bottom: 100 },
  xAxis: {
    type: "value",
    name: "t (Fourier parameter)",
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: -Math.PI,
    max: Math.PI,
    interval: Math.PI / 2,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (val) => {
        const k = val / Math.PI;
        if (Math.abs(k) < 0.01) return "0";
        if (Math.abs(Math.abs(k) - 1) < 0.01) return k < 0 ? "-π" : "π";
        if (Math.abs(Math.abs(k) - 0.5) < 0.01) return k < 0 ? "-π/2" : "π/2";
        return val.toFixed(2);
      },
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "f(t)",
    min: yMin,
    max: yMax,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
