// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Constants
const RISK_FREE_RATE = 2; // percent per year, the origin of the capital market line

// Asset universe: expected returns, volatilities and correlations
const mu = [0.1, 0.085, 0.045, 0.03, 0.075, 0.05];
const sigma = [0.16, 0.19, 0.07, 0.05, 0.2, 0.22];
const correlation = [
  [1.0, 0.75, 0.15, 0.05, 0.55, 0.25],
  [0.75, 1.0, 0.1, 0.0, 0.5, 0.3],
  [0.15, 0.1, 1.0, 0.8, 0.2, 0.05],
  [0.05, 0.0, 0.8, 1.0, 0.1, 0.0],
  [0.55, 0.5, 0.2, 0.1, 1.0, 0.35],
  [0.25, 0.3, 0.05, 0.0, 0.35, 1.0],
];

// Columns: set these to your data's column names
const RISK = "Risk (Annualized Std. Dev., %)"; // role: risk
const RETURN = "Expected Return (Annualized, %)"; // role: return

// Data: replace this block with your own portfolios, one object per row
// (simulated long-only portfolios of the 6-asset universe above)
const data = (() => {
  const rows = [];
  // Deterministic LCG (the browser has no seeded RNG)
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  for (let k = 0; k < 400; k++) {
    // Dirichlet-like weights from normalized exponential draws
    const draws = mu.map(() => -Math.log(1 - rand()));
    const total = draws.reduce((a, b) => a + b, 0);
    const w = draws.map((d) => d / total);
    let variance = 0;
    w.forEach((wi, i) =>
      w.forEach((wj, j) => {
        variance += wi * wj * correlation[i][j] * sigma[i] * sigma[j];
      }),
    );
    rows.push({
      [RISK]: Math.sqrt(variance) * 100,
      [RETURN]: w.reduce((sum, wi, i) => sum + wi * mu[i], 0) * 100,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const round2 = (v) => Number(v.toFixed(2));
const portfolios = data
  .filter((d) => d[RISK] != null && d[RETURN] != null)
  .map((d) => ({
    x: d[RISK],
    y: d[RETURN],
    sharpe: (d[RETURN] - RISK_FREE_RATE) / d[RISK],
  }));

// Efficient frontier: for each target return, the long-only portfolio of the six
// assets with the lowest risk. The optimum has some support set S of assets;
// on S it solves the equality-constrained problem (KKT system), so trying every
// support set and keeping the lowest feasible variance is exact.
const covariance = correlation.map((row, i) =>
  row.map((c, j) => c * sigma[i] * sigma[j]),
);
const solveLinear = (A, b) => {
  const n = b.length;
  const M = A.map((row, i) => [...row, b[i]]);
  for (let c = 0; c < n; c++) {
    let pivot = c;
    for (let r = c + 1; r < n; r++) {
      if (Math.abs(M[r][c]) > Math.abs(M[pivot][c])) pivot = r;
    }
    if (Math.abs(M[pivot][c]) < 1e-12) return null;
    [M[c], M[pivot]] = [M[pivot], M[c]];
    for (let r = c + 1; r < n; r++) {
      const f = M[r][c] / M[c][c];
      for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
    }
  }
  const x = new Array(n).fill(0);
  for (let r = n - 1; r >= 0; r--) {
    let acc = M[r][n];
    for (let k = r + 1; k < n; k++) acc -= M[r][k] * x[k];
    x[r] = acc / M[r][r];
  }
  return x;
};
const efficientRisk = (target) => {
  let best = Infinity;
  for (let mask = 1; mask < 1 << mu.length; mask++) {
    const S = mu.map((_, i) => i).filter((i) => mask & (1 << i));
    const k = S.length;
    if (k < 2) continue;
    const A = Array.from({ length: k + 2 }, () => new Array(k + 2).fill(0));
    S.forEach((i, a) => {
      S.forEach((j, b) => (A[a][b] = covariance[i][j]));
      A[a][k] = A[k][a] = 1;
      A[a][k + 1] = A[k + 1][a] = mu[i];
    });
    const x = solveLinear(A, [...new Array(k).fill(0), 1, target]);
    if (!x || x.slice(0, k).some((v) => v < -1e-9)) continue;
    let variance = 0;
    S.forEach((i, a) =>
      S.forEach((j, b) => (variance += x[a] * x[b] * covariance[i][j])),
    );
    best = Math.min(best, variance);
  }
  return Math.sqrt(best) * 100;
};
const maxMu = Math.max(...mu);
const STEPS = 300;
const curve = Array.from({ length: STEPS }, (_, s) => {
  const r = Math.min(...mu) + ((maxMu - Math.min(...mu)) * s) / STEPS;
  return { x: efficientRisk(r), y: r * 100 };
});
// The most return-heavy asset alone closes the curve at its top end
curve.push({ x: sigma[mu.indexOf(maxMu)] * 100, y: maxMu * 100 });
// The frontier starts at the minimum variance portfolio
const startIdx = curve.reduce((a, p, i) => (p.x < curve[a].x ? i : a), 0);
const frontier = curve.slice(startIdx);
const minVariance = frontier[0];
// Tangency portfolio: the frontier point with the highest Sharpe ratio
const maxSharpe = frontier.reduce(
  (a, p) =>
    (p.y - RISK_FREE_RATE) / p.x > (a.y - RISK_FREE_RATE) / a.x ? p : a,
  frontier[0],
);

// Capital market line: from the risk-free rate through the tangency portfolio
const cmlSlope = (maxSharpe.y - RISK_FREE_RATE) / maxSharpe.x;
const cmlEndRisk = frontier[frontier.length - 1].x * 1.15;

// The dense core of the cloud gets smaller, lighter markers so the frontier reads
const risks = portfolios.map((p) => p.x).sort((a, b) => a - b);
const coreLow = risks[Math.floor(risks.length * 0.2)];
const coreHigh = risks[Math.floor(risks.length * 0.8)];
const sharpeValues = portfolios.map((p) => p.sharpe);
const sharpeMin = Math.min(...sharpeValues);
const sharpeMax = Math.max(...sharpeValues);

// Imprint marks ramp: interpolate t.seqMarks [position, hex] stops at frac
const rampColor = (frac) => {
  const stops = t.seqMarks;
  let i = 1;
  while (i < stops.length - 1 && frac > stops[i][0]) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const f = Math.min(1, Math.max(0, (frac - p0) / (p1 - p0)));
  const ch = (hex, s) => parseInt(hex.slice(s, s + 2), 16);
  const mix = (s) => Math.round(ch(c0, s) + (ch(c1, s) - ch(c0, s)) * f);
  return `rgb(${mix(1)}, ${mix(3)}, ${mix(5)})`;
};

// Sharpe-ratio bins: one cloud series per bin, so the legend is the color key
const BINS = 5;
const binWidth = (sharpeMax - sharpeMin) / BINS;
const cloudSeries = Array.from({ length: BINS }, (_, b) => {
  const lo = sharpeMin + b * binWidth;
  const hi = lo + binWidth;
  return {
    name: `Sharpe ${lo.toFixed(2)}–${hi.toFixed(2)}`,
    type: "scatter",
    color: rampColor((b + 0.5) / BINS),
    opacity: 0.7,
    marker: { symbol: "circle", radius: 4 },
    data: portfolios
      .filter((p) => p.sharpe >= lo && (b === BINS - 1 ? true : p.sharpe < hi))
      .map((p) => ({
        x: round2(p.x),
        y: round2(p.y),
        sharpe: round2(p.sharpe),
        marker: p.x >= coreLow && p.x <= coreHigh ? { radius: 3 } : undefined,
      })),
  };
});

const labelStyle = {
  color: t.ink,
  fontSize: "14px",
  textOutline: "none",
  fontWeight: "600",
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "frontier-efficient · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Simulated 6-asset universe · point color encodes the Sharpe ratio`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: RISK, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value}%",
    },
  },
  yAxis: {
    title: { text: RETURN, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value}%",
    },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink },
    pointFormatter: function () {
      const sharpe =
        this.sharpe !== undefined ? `<br/>Sharpe: ${this.sharpe}` : "";
      return `Risk: ${this.x}%<br/>Return: ${this.y}%${sharpe}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { marker: { radius: 4, lineWidth: 0 } },
  },
  series: [
    ...cloudSeries,
    {
      name: "Efficient frontier",
      type: "line",
      data: frontier.map((p) => [round2(p.x), round2(p.y)]),
      color: t.palette[0],
      lineWidth: 3.5,
      marker: { enabled: false },
      zIndex: 3,
    },
    {
      name: "Capital market line",
      type: "line",
      data: [
        [0, RISK_FREE_RATE],
        [round2(cmlEndRisk), round2(RISK_FREE_RATE + cmlSlope * cmlEndRisk)],
      ],
      color: t.palette[3],
      dashStyle: "Dash",
      lineWidth: 2.5,
      marker: { enabled: false },
      zIndex: 2,
    },
    {
      name: "Minimum variance portfolio",
      type: "scatter",
      data: [{ x: round2(minVariance.x), y: round2(minVariance.y) }],
      color: t.palette[1],
      marker: { symbol: "triangle", radius: 9, lineColor: t.ink, lineWidth: 1 },
      dataLabels: {
        enabled: true,
        format: "Min Variance",
        y: 26,
        style: labelStyle,
      },
      zIndex: 4,
    },
    {
      name: "Max Sharpe (tangency) portfolio",
      type: "scatter",
      data: [{ x: round2(maxSharpe.x), y: round2(maxSharpe.y) }],
      color: t.palette[2],
      marker: { symbol: "diamond", radius: 9, lineColor: t.ink, lineWidth: 1 },
      dataLabels: {
        enabled: true,
        format: "Max Sharpe",
        y: -20,
        style: labelStyle,
      },
      zIndex: 4,
    },
  ],
});
