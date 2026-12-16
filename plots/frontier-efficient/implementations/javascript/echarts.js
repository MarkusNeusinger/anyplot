// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0"))
      .join("")
  );
};
const seqColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// Small linear-algebra helpers (Gauss-Jordan inverse, matrix/vector ops)
function invertMatrix(matrix) {
  const n = matrix.length;
  const aug = matrix.map((row, i) => [
    ...row,
    ...Array.from({ length: n }, (_, j) => (i === j ? 1 : 0)),
  ]);
  for (let col = 0; col < n; col++) {
    let pivotRow = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(aug[r][col]) > Math.abs(aug[pivotRow][col])) pivotRow = r;
    }
    [aug[col], aug[pivotRow]] = [aug[pivotRow], aug[col]];
    const pivot = aug[col][col];
    for (let j = 0; j < 2 * n; j++) aug[col][j] /= pivot;
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const factor = aug[r][col];
      for (let j = 0; j < 2 * n; j++) aug[r][j] -= factor * aug[col][j];
    }
  }
  return aug.map((row) => row.slice(n));
}
const matVec = (m, v) => m.map((row) => row.reduce((s, x, j) => s + x * v[j], 0));
const dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const RISK = "risk"; // role: risk
const RETURN = "return"; // role: return
const WEIGHT_COLS = ["US Equities", "Intl Equities", "Real Estate", "Corp Bonds", "Commodities"]; // role: weight_

// Constants
const RISK_FREE_RATE = 0.025;

// Data: replace this block with your own records, one object per row
// 400 random long-only portfolios of a 5-asset universe: risk, return and one weight column per asset
const assetNames = WEIGHT_COLS;
const mu = [0.11, 0.09, 0.08, 0.045, 0.07];
const vol = [0.18, 0.2, 0.16, 0.06, 0.24];
const corr = [
  [1.0, 0.65, 0.35, -0.1, 0.15],
  [0.65, 1.0, 0.3, -0.05, 0.2],
  [0.35, 0.3, 1.0, 0.05, 0.1],
  [-0.1, -0.05, 0.05, 1.0, -0.05],
  [0.15, 0.2, 0.1, -0.05, 1.0],
];
const cov = corr.map((row, i) => row.map((c, j) => c * vol[i] * vol[j]));
const rand = makeLcg(42);
const data = Array.from({ length: 400 }, () => {
  const draws = assetNames.map(() => -Math.log(Math.max(rand(), 1e-9)));
  const drawSum = draws.reduce((s, x) => s + x, 0);
  const weights = draws.map((x) => x / drawSum);
  const row = { [RISK]: Math.sqrt(dot(weights, matVec(cov, weights))), [RETURN]: dot(weights, mu) };
  assetNames.forEach((name, k) => {
    row[name] = weights[k];
  });
  return row;
});

// Plot: reads only data and the constants above
// Recover the asset universe from the portfolios: return = w . mu and risk^2 = w' S w are
// linear in mu and S, so least squares over the weight columns gives both exactly.
const rows = data.filter((d) => Number.isFinite(d[RISK]) && Number.isFinite(d[RETURN]));
const weightCols = WEIGHT_COLS;
const nAssets = weightCols.length;
const weightRows = rows.map((d) => weightCols.map((c) => d[c] ?? 0));
const solveLeastSquares = (features, target) => {
  const width = features[0].length;
  const gram = Array.from({ length: width }, (_, i) =>
    Array.from({ length: width }, (_, j) => features.reduce((s, f) => s + f[i] * f[j], 0)),
  );
  const rhs = Array.from({ length: width }, (_, i) => features.reduce((s, f, r) => s + f[i] * target[r], 0));
  return matVec(invertMatrix(gram), rhs);
};
const muEst = solveLeastSquares(weightRows, rows.map((d) => d[RETURN]));
const pairs = weightCols.flatMap((_, i) => weightCols.map((__, j) => [i, j]).filter(([, j]) => j >= i));
const covTheta = solveLeastSquares(
  weightRows.map((w) => pairs.map(([i, j]) => (i === j ? 1 : 2) * w[i] * w[j])),
  rows.map((d) => d[RISK] ** 2),
);
const covEst = Array.from({ length: nAssets }, () => Array(nAssets).fill(0));
pairs.forEach(([i, j], k) => {
  covEst[i][j] = covTheta[k];
  covEst[j][i] = covTheta[k];
});

// Mean-variance frontier (closed-form Merton solution)
const invCov = invertMatrix(covEst);
const ones = muEst.map(() => 1);
const invCovOnes = matVec(invCov, ones);
const invCovMu = matVec(invCov, muEst);
const scalarA = dot(ones, invCovOnes);
const scalarB = dot(ones, invCovMu);
const scalarC = dot(muEst, invCovMu);
const scalarD = scalarA * scalarC - scalarB * scalarB;
const minVarReturn = scalarB / scalarA;
const minVarRisk = Math.sqrt(1 / scalarA);
const frontierReturnMax = Math.max(...rows.map((d) => d[RETURN])) * 1.12;
const frontierSteps = 80;
const frontierPoints = Array.from({ length: frontierSteps + 1 }, (_, i) => {
  const r = minVarReturn + ((frontierReturnMax - minVarReturn) * i) / frontierSteps;
  const variance = (scalarA * r * r - 2 * scalarB * r + scalarC) / scalarD;
  return [Math.sqrt(Math.max(variance, 0)) * 100, r * 100];
});

// Tangency (max Sharpe ratio) portfolio and the capital market line through it
const excessInvCov = matVec(invCov, muEst.map((m) => m - RISK_FREE_RATE));
const excessSum = excessInvCov.reduce((s, x) => s + x, 0);
const tangencyWeights = excessInvCov.map((x) => x / excessSum);
const tangencyReturn = dot(tangencyWeights, muEst);
const tangencyRisk = Math.sqrt(dot(tangencyWeights, matVec(covEst, tangencyWeights)));
const cmlSlope = (tangencyReturn - RISK_FREE_RATE) / tangencyRisk;
const cmlMaxRisk = Math.min(Math.max(...rows.map((d) => d[RISK])), (frontierReturnMax - RISK_FREE_RATE) / cmlSlope);
const capitalMarketLine = [
  [0, RISK_FREE_RATE * 100],
  [cmlMaxRisk * 100, (RISK_FREE_RATE + cmlSlope * cmlMaxRisk) * 100],
];
const minVarPoint = [minVarRisk * 100, minVarReturn * 100];
const maxSharpePoint = [tangencyRisk * 100, tangencyReturn * 100];

// Scatter of the random portfolios, Sharpe ratio as the third dimension
const randomPortfolios = rows.map((d) => [
  d[RISK] * 100,
  d[RETURN] * 100,
  (d[RETURN] - RISK_FREE_RATE) / d[RISK],
]);
const sharpeValues = randomPortfolios.map((d) => d[2]);
// Round outward to 0.05 so the color bar ends carry round, readable Sharpe values
const sharpeMin = Math.floor(Math.min(...sharpeValues) * 20) / 20;
const sharpeMax = Math.ceil(Math.max(...sharpeValues) * 20) / 20;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "frontier-efficient · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    // Line-only glyphs copy each line's weight and dash; the zero-length "M0,0M22,12" pins the box to 22 x 12
    data: [
      { name: "Efficient Frontier", icon: "path://M0,4h22v4h-22zM0,0M22,12", itemStyle: { color: t.ink } },
      { name: "Capital Market Line", icon: "path://M0,5h6v2h-6zM8,5h6v2h-6zM16,5h6v2h-6zM0,0M22,12", itemStyle: { color: t.ink } },
      { name: "Min-Variance Portfolio", icon: "diamond", itemStyle: { color: t.ink } },
      { name: "Max-Sharpe Portfolio", icon: "pin", itemStyle: { color: t.ink } },
    ],
    top: 64,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 22,
    itemHeight: 12,
  },
  grid: { left: 110, right: 190, top: 140, bottom: 90 },
  xAxis: {
    type: "value",
    name: "Risk — Annualized Volatility (%)",
    nameLocation: "middle",
    nameGap: 42,
    min: 0,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Expected Return — Annualized (%)",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  visualMap: {
    type: "continuous",
    seriesIndex: 0,
    dimension: 2,
    min: sharpeMin,
    max: sharpeMax,
    orient: "vertical",
    right: 16,
    top: "middle",
    itemWidth: 18,
    itemHeight: 220,
    text: [`High Sharpe ${sharpeMax.toFixed(2)}`, `Low Sharpe ${sharpeMin.toFixed(2)}`],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: seqColors },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      Array.isArray(p.value) && p.value.length >= 3
        ? `Risk: ${p.value[0].toFixed(1)}%<br/>Return: ${p.value[1].toFixed(1)}%<br/>Sharpe: ${p.value[2].toFixed(2)}`
        : `${p.seriesName}<br/>Risk: ${p.value[0].toFixed(1)}%<br/>Return: ${p.value[1].toFixed(1)}%`,
  },
  series: [
    {
      name: "Random Portfolios",
      type: "scatter",
      data: randomPortfolios,
      symbolSize: 7,
      itemStyle: { opacity: 0.45 },
    },
    {
      name: "Efficient Frontier",
      type: "line",
      data: frontierPoints,
      showSymbol: false,
      smooth: true,
      lineStyle: { color: t.ink, width: 4 },
      itemStyle: { color: t.ink },
      z: 3,
    },
    {
      name: "Capital Market Line",
      type: "line",
      data: capitalMarketLine,
      showSymbol: false,
      lineStyle: { color: t.ink, width: 2.5, type: "dashed" },
      itemStyle: { color: t.ink },
      z: 2,
    },
    {
      name: "Min-Variance Portfolio",
      type: "scatter",
      data: [minVarPoint],
      symbol: "diamond",
      symbolSize: 24,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      label: {
        show: true,
        formatter: "Min Variance",
        position: "bottom",
        distance: 10,
        color: t.ink,
        fontSize: 14,
      },
      z: 4,
    },
    {
      name: "Max-Sharpe Portfolio",
      type: "scatter",
      data: [maxSharpePoint],
      symbol: "pin",
      symbolSize: 34,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      label: {
        show: true,
        formatter: "Max Sharpe",
        position: "top",
        distance: 8,
        color: t.ink,
        fontSize: 14,
      },
      z: 4,
    },
  ],
});
