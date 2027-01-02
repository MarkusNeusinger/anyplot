// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants
const RISK_FREE_RATE = 0.02; // the rate at zero risk, anchors the capital market line
const N_SHARPE_BANDS = 5; // the color key splits the Sharpe range into this many bands

// Asset universe behind the simulated portfolios (domain constants, true for any data)
const ASSET_MU = [0.03, 0.045, 0.07, 0.09, 0.08, 0.12]; // annualized expected return per asset
const ASSET_VOL = [0.04, 0.06, 0.14, 0.16, 0.18, 0.24]; // annualized std dev per asset
const ASSET_CORR = [
  [1.0, 0.75, 0.1, 0.05, 0.0, -0.05],
  [0.75, 1.0, 0.2, 0.15, 0.1, 0.05],
  [0.1, 0.2, 1.0, 0.55, 0.45, 0.35],
  [0.05, 0.15, 0.55, 1.0, 0.7, 0.55],
  [0.0, 0.1, 0.45, 0.7, 1.0, 0.65],
  [-0.05, 0.05, 0.35, 0.55, 0.65, 1.0],
];
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return (state >>> 8) / 16777216;
  };
}
// Uniform sample from the simplex: normalize exponential draws
function randomWeights(rng) {
  const draws = ASSET_MU.map(() => -Math.log(1 - rng()));
  const total = draws.reduce((a, b) => a + b, 0);
  return draws.map((d) => d / total);
}
function simulatePortfolio(weights) {
  const ret = weights.reduce((sum, w, i) => sum + w * ASSET_MU[i], 0);
  let variance = 0;
  weights.forEach((wi, i) => {
    weights.forEach((wj, j) => {
      variance += wi * wj * ASSET_VOL[i] * ASSET_VOL[j] * ASSET_CORR[i][j];
    });
  });
  return { [RISK]: Math.sqrt(variance), [RETURN]: ret };
}

// Columns: set these to your data's column names
const RISK = "Risk (Annualized Std Dev)"; // role: risk
const RETURN = "Expected Return (Annualized)"; // role: return

// Data: replace this block with your own portfolios, one object per row
const displayRng = makeLcg(42);
const data = Array.from({ length: 300 }, () => simulatePortfolio(randomWeights(displayRng)));

// Plot: reads only data and the constants above
const sharpeOf = (p) => (p[RETURN] - RISK_FREE_RATE) / p[RISK];

// Long-only efficient frontier, exact: for a target return, the lowest variance over every subset of
// assets held (equality-constrained KKT system), keeping the best subset whose weights are all >= 0
const ASSET_COV = ASSET_CORR.map((row, i) => row.map((c, j) => c * ASSET_VOL[i] * ASSET_VOL[j]));
const solveLinear = (m, rhs) => {
  const n = rhs.length;
  const a = m.map((row, i) => [...row, rhs[i]]);
  for (let c = 0; c < n; c++) {
    let piv = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(a[r][c]) > Math.abs(a[piv][c])) piv = r;
    if (Math.abs(a[piv][c]) < 1e-12) return null;
    [a[c], a[piv]] = [a[piv], a[c]];
    for (let r = 0; r < n; r++) {
      if (r === c) continue;
      const f = a[r][c] / a[c][c];
      for (let k = c; k <= n; k++) a[r][k] -= f * a[c][k];
    }
  }
  return a.map((row, i) => row[n] / row[i]);
};
const minVarianceFor = (targetReturn) => {
  let best = null;
  for (let mask = 1; mask < 1 << ASSET_MU.length; mask++) {
    const idx = ASSET_MU.map((_, i) => i).filter((i) => mask & (1 << i));
    const k = idx.length;
    const cons = targetReturn === null ? [idx.map(() => 1)] : [idx.map(() => 1), idx.map((i) => ASSET_MU[i])];
    const rhs = [...idx.map(() => 0), 1, ...(targetReturn === null ? [] : [targetReturn])];
    const size = k + cons.length;
    const m = Array.from({ length: size }, (_, r) =>
      Array.from({ length: size }, (_, c) => {
        if (r < k && c < k) return ASSET_COV[idx[r]][idx[c]];
        if (r < k) return cons[c - k][r];
        if (c < k) return cons[r - k][c];
        return 0;
      }),
    );
    const sol = solveLinear(m, rhs);
    if (!sol || sol.slice(0, k).some((w) => w < -1e-9)) continue;
    const w = ASSET_MU.map(() => 0);
    idx.forEach((i, j) => (w[i] = sol[j]));
    const point = simulatePortfolio(w);
    if (!best || point[RISK] < best[RISK]) best = point;
  }
  return best;
};

// Frontier: from the minimum variance portfolio up to just above the best return in the cloud
const N_FRONTIER = 240;
const minVariancePortfolio = minVarianceFor(null);
const topReturn = Math.min(Math.max(...data.map((p) => p[RETURN])) * 1.05, Math.max(...ASSET_MU) * 0.995);
const efficientFrontier = Array.from({ length: N_FRONTIER + 1 }, (_, i) =>
  minVarianceFor(minVariancePortfolio[RETURN] + ((topReturn - minVariancePortfolio[RETURN]) * i) / N_FRONTIER),
);
const tangencyPortfolio = efficientFrontier.reduce((best, p) => (sharpeOf(p) > sharpeOf(best) ? p : best));
const maxRisk = Math.max(...data.map((p) => p[RISK]));

// Capital market line: from the risk-free rate through the tangency portfolio
const cmlMaxRisk = maxRisk * 1.05;
const capitalMarketLine = [
  { x: 0, y: RISK_FREE_RATE },
  { x: cmlMaxRisk, y: RISK_FREE_RATE + sharpeOf(tangencyPortfolio) * cmlMaxRisk },
];

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Sharpe color key: equal-width bands over the displayed portfolios, one dataset per band
const sharpeValues = data.map(sharpeOf).filter((s) => Number.isFinite(s));
const sharpeMin = Math.min(...sharpeValues);
const sharpeMax = Math.max(...sharpeValues);
const bandWidth = (sharpeMax - sharpeMin) / N_SHARPE_BANDS || 1;
const sharpeBandDatasets = Array.from({ length: N_SHARPE_BANDS }, (_, b) => {
  const lo = sharpeMin + b * bandWidth;
  const hi = lo + bandWidth;
  const members = data.filter((p) => {
    const band = Math.min(N_SHARPE_BANDS - 1, Math.floor((sharpeOf(p) - sharpeMin) / bandWidth));
    return band === b;
  });
  return {
    label: `Sharpe ${lo.toFixed(2)} to ${hi.toFixed(2)}`,
    data: members.map((p) => ({ x: p[RISK], y: p[RETURN] })),
    pointBackgroundColor: rampAt(t.seqMarks, (b + 0.5) / N_SHARPE_BANDS),
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1,
    pointRadius: 6,
    pointHoverRadius: 6,
    showLine: false,
    order: 5,
  };
});

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Title (scaled to length, see prompts/plot-generator.md)
const TITLE = "6-Asset Portfolio Universe · frontier-efficient · javascript · chartjs · anyplot.ai";
const TITLE_FONT_SIZE = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...sharpeBandDatasets,
      {
        label: "Efficient Frontier",
        data: efficientFrontier.map((p) => ({ x: p[RISK], y: p[RETURN] })),
        borderColor: t.palette[0],
        borderWidth: 4.5,
        pointStyle: "line",
        pointRadius: 0,
        showLine: true,
        fill: false,
        tension: 0,
        order: 3,
      },
      {
        label: "Capital Market Line",
        data: capitalMarketLine,
        borderColor: t.ink,
        borderWidth: 2.5,
        borderDash: [10, 6],
        pointStyle: "line",
        pointRadius: 0,
        showLine: true,
        fill: false,
        order: 4,
      },
      {
        label: "Min Variance Portfolio",
        data: [{ x: minVariancePortfolio[RISK], y: minVariancePortfolio[RETURN] }],
        pointStyle: "rectRot",
        pointRadius: 13,
        pointBackgroundColor: t.palette[1],
        pointBorderColor: t.ink,
        pointBorderWidth: 2,
        showLine: false,
        order: 1,
      },
      {
        label: "Max Sharpe (Tangency) Portfolio",
        data: [{ x: tangencyPortfolio[RISK], y: tangencyPortfolio[RETURN] }],
        pointStyle: "triangle",
        pointRadius: 14,
        pointBackgroundColor: t.palette[2],
        pointBorderColor: t.ink,
        pointBorderWidth: 2,
        showLine: false,
        order: 0,
      },
      {
        label: "Risk-Free Rate",
        data: [{ x: 0, y: RISK_FREE_RATE }],
        pointStyle: "circle",
        pointRadius: 8,
        pointBackgroundColor: t.inkSoft,
        pointBorderColor: t.ink,
        pointBorderWidth: 1.5,
        showLine: false,
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 24, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: TITLE_FONT_SIZE, weight: "500" },
        padding: { bottom: 18 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.inkSoft, font: { size: 14 }, usePointStyle: true, boxWidth: 14, padding: 14 },
      },
    },
    scales: {
      x: {
        min: 0,
        title: { display: true, text: RISK, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (value) => `${Math.round(value * 100)}%` },
        grid: { color: t.grid },
      },
      y: {
        min: 0,
        title: { display: true, text: RETURN, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (value) => `${Math.round(value * 100)}%` },
        grid: { color: t.grid },
      },
    },
  },
});
