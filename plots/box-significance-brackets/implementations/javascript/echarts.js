// anyplot.ai
// box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Simpson's rule over cos(θ)^(df−1), the t density after x = sqrt(df)·tan(θ)
const simpson = (a, b, df, steps = 2000) => {
  const h = (b - a) / steps;
  let sum = 0;
  for (let k = 0; k <= steps; k++) {
    const w = k === 0 || k === steps ? 1 : k % 2 ? 4 : 2;
    sum += w * Math.cos(a + k * h) ** (df - 1);
  }
  return (sum * h) / 3;
};
// Two-sided p of Student's t
const tTwoSided = (tValue, df) => {
  const theta0 = Math.atan(Math.abs(tValue) / Math.sqrt(df));
  return simpson(theta0, Math.PI / 2, df) / simpson(0, Math.PI / 2, df);
};
// Quantile with linear interpolation between order statistics (R type 7)
const quantile = (sorted, q) => {
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  return sorted[lo] + (sorted[Math.min(lo + 1, sorted.length - 1)] - sorted[lo]) * (pos - lo);
};

// Columns: set these to your data's column names
const BITRATE = "Streaming quality";  // role: group
const SCORE = "Listener rating (0–100)";  // role: value

// Data: replace this block with your own records, one object per row
const lcg = (() => {
  let s = 20261223;
  return () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
})();
const normal = () => Math.sqrt(-2 * Math.log(1 - lcg())) * Math.cos(2 * Math.PI * lcg());
const tiers = [
  { name: "96 kbps", mean: 58, sd: 10 },
  { name: "160 kbps", mean: 73, sd: 8 },
  { name: "320 kbps", mean: 83, sd: 6 },
  { name: "Lossless", mean: 86, sd: 6 },
];
const data = tiers.flatMap((tier) =>
  Array.from({ length: 18 }, () => ({
    [BITRATE]: tier.name,
    [SCORE]: Math.round(Math.min(100, Math.max(0, tier.mean + tier.sd * normal()))),
  })),
);
data.push({ [BITRATE]: "320 kbps", [SCORE]: 54 });  // a listener who missed the artefacts' cue

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[BITRATE]))];
const samples = groups.map((g) =>
  data.filter((d) => d[BITRATE] === g && d[SCORE] != null).map((d) => d[SCORE]).sort((a, b) => a - b),
);

// Box statistics: quartiles, whiskers to the last value inside 1.5 IQR, outliers beyond
const stats = samples.map((v) => {
  const q1 = quantile(v, 0.25);
  const q3 = quantile(v, 0.75);
  const iqr = q3 - q1;
  const inside = v.filter((x) => x >= q1 - 1.5 * iqr && x <= q3 + 1.5 * iqr);
  return {
    box: [inside[0], q1, quantile(v, 0.5), q3, inside[inside.length - 1]],
    outliers: v.filter((x) => x < q1 - 1.5 * iqr || x > q3 + 1.5 * iqr),
    top: v[v.length - 1],
  };
});

// Pairwise t tests with the SD pooled over all groups, Benjamini–Hochberg over every pair
const mean = (v) => v.reduce((s, x) => s + x, 0) / v.length;
const nTotal = samples.reduce((s, v) => s + v.length, 0);
const dfPooled = nTotal - samples.length;
const pooledVar = samples.reduce((s, v) => s + v.reduce((a, x) => a + (x - mean(v)) ** 2, 0), 0) / dfPooled;
const pairs = groups.flatMap((_, i) =>
  groups.slice(i + 1).map((__, k) => {
    const j = i + 1 + k;
    const tValue = (mean(samples[i]) - mean(samples[j])) /
      Math.sqrt(pooledVar * (1 / samples[i].length + 1 / samples[j].length));
    return { i, j, p: tTwoSided(tValue, dfPooled) };
  }),
);
const byP = [...pairs].sort((a, b) => a.p - b.p);
let running = 1;
for (let r = byP.length - 1; r >= 0; r--) {
  running = Math.min(running, (byP[r].p * byP.length) / (r + 1));
  byP[r].adj = running;
}

// Bracket levels: narrow pairs first, each above the marks it spans and above any bracket it would touch
const valueMin = Math.min(...samples.flat());
const valueMax = Math.max(...samples.flat());
const span = valueMax - valueMin;
const gap = span * 0.07;
const tick = span * 0.025;
const placed = [];
for (const pair of [...pairs].sort((a, b) => a.j - a.i - (b.j - b.i) || a.i - b.i)) {
  let y = Math.max(...stats.slice(pair.i, pair.j + 1).map((s) => s.top)) + gap;
  for (const other of placed) {
    if (other.i <= pair.j && pair.i <= other.j) y = Math.max(y, other.y + gap);
  }
  placed.push({ ...pair, y });
}
const yTop = Math.max(...placed.map((b) => b.y)) + gap * 0.9;
const step = 10 ** Math.floor(Math.log10(span / 4));
const yMin = Math.floor((valueMin - span * 0.04) / step) * step;
const labelCeil = Math.ceil(valueMax / step) * step;
const pLabel = (p) => (p < 0.001 ? "P < 0.001" : `P = ${p.toFixed(3)}`);
const fillAlpha = (hex) => `${hex}59`;
// Four ordered steps of the Imprint sequential marks ramp, 96 kbps (low) to Lossless (high)
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * ((v - p0) / (p1 - p0))).toString(16).padStart(2, "0")).join("");
};
const tierColors = groups.map((_, i) => rampAt(t.seqMarks, i / (groups.length - 1)));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: [
    {
      text: "Codec Listening Test · box-significance-brackets · javascript · echarts · anyplot.ai",
      left: "center",
      top: 22,
      textStyle: { color: t.ink, fontSize: 19, fontWeight: 600 },
    },
    {
      text:
        `Two-sided t tests with the SD pooled over all ${groups.length} groups (df = ${dfPooled}); ` +
        `P values Benjamini–Hochberg corrected over all ${pairs.length} pairs. ` +
        `Each tier rated by its own listener panel. Boxes: quartiles and median; whiskers: 1.5 × IQR; dots: outliers.`,
      left: "center",
      bottom: 18,
      textStyle: { color: t.inkSoft, fontSize: 14, fontWeight: "normal" },
    },
  ],
  grid: { left: 110, right: 60, top: 80, bottom: 120 },
  xAxis: [
    {
      type: "category",
      data: groups,
      name: BITRATE,
      nameLocation: "middle",
      nameGap: 44,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 15 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    { type: "value", min: -0.5, max: groups.length - 0.5, show: false },
  ],
  yAxis: {
    type: "value",
    min: yMin,
    max: yTop,
    name: SCORE,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => (v <= labelCeil ? `${v}` : "") },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "boxplot",
      name: SCORE,
      boxWidth: ["30%", "52%"],
      data: stats.map((s, i) => ({
        value: s.box,
        itemStyle: { color: fillAlpha(tierColors[i]), borderColor: tierColors[i], borderWidth: 3 },
      })),
    },
    {
      type: "scatter",
      name: "Outliers",
      symbolSize: 16,
      data: stats.flatMap((s, i) =>
        s.outliers.map((v) => ({ value: [i, v], itemStyle: { color: tierColors[i], borderColor: t.pageBg, borderWidth: 1.5 } })),
      ),
    },
    ...placed.map((b) => ({
      type: "line",
      xAxisIndex: 1,
      symbol: "none",
      silent: true,
      lineStyle: { color: t.ink, width: 2.5 },
      data: [[b.i, b.y - tick], [b.i, b.y], [b.j, b.y], [b.j, b.y - tick]],
    })),
    {
      type: "scatter",
      xAxisIndex: 1,
      symbolSize: 1,
      silent: true,
      itemStyle: { color: "transparent" },
      label: { show: true, position: "top", distance: 4, color: t.ink, fontSize: 15, formatter: (p) => p.data.text },
      data: placed.map((b) => ({ value: [(b.i + b.j) / 2, b.y], text: pLabel(b.adj) })),
    },
  ],
});
