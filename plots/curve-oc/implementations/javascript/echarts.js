// anyplot.ai
// curve-oc: Operating Characteristic (OC) Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Binomial coefficient (numerically stable for n <= 200)
function binomCoeff(n, k) {
  if (k === 0 || k === n) return 1;
  if (k > n - k) k = n - k;
  let c = 1;
  for (let i = 0; i < k; i++) c = (c * (n - i)) / (i + 1);
  return c;
}

// P(accept | n, c, p) = sum_{k=0}^{c} C(n,k) * p^k * (1-p)^(n-k)
function ocProb(n, c, p) {
  if (p <= 0) return 1;
  if (p >= 1) return 0;
  let sum = 0;
  for (let k = 0; k <= c; k++) {
    sum += binomCoeff(n, k) * Math.pow(p, k) * Math.pow(1 - p, n - k);
  }
  return Math.min(1, Math.max(0, sum));
}

// Columns: set these to your data's column names
const FRACTION = "Fraction Defective (p)";  // role: fraction_defective
const PROBABILITY = "Probability of Acceptance";  // role: probability_acceptance
const PLAN = "Sampling plan";  // role: sample_plan

// Constants
const AQL = 0.02;   // Acceptable Quality Level
const LTPD = 0.10;  // Lot Tolerance Percent Defective

// Data: one record per (plan, fraction defective); replace with your own rows
const PLANS = [
  { n: 50, c: 1 },
  { n: 50, c: 2 },
  { n: 100, c: 2 },
  { n: 100, c: 3 },
];
const data = PLANS.flatMap(({ n, c }) =>
  Array.from({ length: 201 }, (_, i) => {
    const p = +((i * 0.2) / 200).toFixed(6);
    return { [FRACTION]: p, [PROBABILITY]: +ocProb(n, c, p).toFixed(6), [PLAN]: `n=${n}, c=${c}` };
  })
);

// Plot: reads only data and the constants above
const plans = [...new Set(data.map((d) => d[PLAN]))];
const xMax = Math.max(...data.map((d) => d[FRACTION]));

const refLineStyle = {
  silent: true,
  symbol: "none",
  animation: false,
  lineStyle: { type: "dashed", color: t.inkSoft, width: 1.5, opacity: 0.65 },
  label: { show: true, fontSize: 14, color: t.inkSoft, formatter: "{b}" },
  data: [
    { name: "AQL (2%)",  xAxis: AQL,  label: { position: "end", fontSize: 16 } },
    { name: "LTPD (10%)", xAxis: LTPD, label: { position: "end", fontSize: 16 } },
  ],
};

// Risks read off the first plan's curve: producer's risk at AQL, consumer's risk at LTPD
const firstPlan = data.filter((d) => d[PLAN] === plans[0]);
const probAt = (p) => firstPlan.reduce((a, b) => (Math.abs(b[FRACTION] - p) < Math.abs(a[FRACTION] - p) ? b : a))[PROBABILITY];
const planNote = plans[0];
// Label anchors sit in the space the curves leave free: above/right of every curve near AQL
// (just above the 80% grid line) and above every curve just right of LTPD.
const alphaAnchor = [AQL + 0.02, 0.825];
const betaAnchor = [LTPD + 0.008, 0.22];
const riskPoints = {
  silent: true,
  symbol: "circle",
  symbolSize: 16,
  itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
  label: { show: false },
  data: [
    { coord: [AQL, probAt(AQL)] },
    { coord: [LTPD, probAt(LTPD)] },
    {
      coord: alphaAnchor,
      symbolSize: 0,
      label: { show: true, position: "right", distance: 6, fontSize: 16, color: t.ink, formatter: `α = ${((1 - probAt(AQL)) * 100).toFixed(0)}% (${planNote})` },
    },
    {
      coord: betaAnchor,
      symbolSize: 0,
      label: { show: true, position: "right", distance: 6, fontSize: 16, color: t.ink, formatter: `β = ${(probAt(LTPD) * 100).toFixed(0)}% (${planNote})` },
    },
  ],
};
// Thin leader lines from each risk point to its label, in the text color
const leaderLine = (from, to) => [
  { coord: from, symbol: "none", lineStyle: { type: "solid", color: t.ink, width: 1.5, opacity: 1 }, label: { show: false } },
  { coord: to, symbol: "none" },
];
const leaders = [
  leaderLine([AQL, probAt(AQL)], alphaAnchor),
  leaderLine([LTPD, probAt(LTPD)], betaAnchor),
];

const curveSeries = plans.map((plan, idx) => ({
  name: plan,
  type: "line",
  data: data.filter((d) => d[PLAN] === plan).map((d) => [d[FRACTION], d[PROBABILITY]]),
  lineStyle: { width: 3.5, color: t.palette[idx] },
  itemStyle: { color: t.palette[idx] },
  symbol: "none",
  z: 3,
  ...(idx === 0 ? { markLine: { ...refLineStyle, data: [...refLineStyle.data, ...leaders] }, markPoint: riskPoints } : {}),
}));

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "curve-oc · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
  },
  legend: {
    top: 100,
    right: 36,
    orient: "vertical",
    textStyle: { color: t.ink, fontSize: 16 },
    itemGap: 14,
    itemWidth: 28,
    itemHeight: 4,
  },
  grid: { left: 120, right: 200, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
    name: FRACTION,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: 0,
    max: xMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (v * 100).toFixed(0) + "%",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: PROBABILITY,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: 0,
    max: 1,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (v * 100).toFixed(0) + "%",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      const p = params[0].data[0];
      let s = `<b>p = ${(p * 100).toFixed(1)}%</b><br/>`;
      params.forEach((item) => {
        s += `${item.marker} ${item.seriesName}: ${(item.data[1] * 100).toFixed(1)}%<br/>`;
      });
      return s;
    },
  },
  series: curveSeries,
});
