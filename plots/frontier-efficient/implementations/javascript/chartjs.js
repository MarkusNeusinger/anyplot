// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Constants
const RISK_FREE_RATE = 0.02; // annualized, the intercept of the capital market line

// Columns: set these to your data's column names
const RISK = "Risk (Annualized Std Dev)"; // role: risk
const RETURN = "Expected Return (Annualized)"; // role: return

// Data: replace this block with your own records, one object per portfolio
const data = (() => {
  const assetReturn = [0.03, 0.045, 0.07, 0.09, 0.08, 0.12]; // Govt Bonds, Corp Bonds, REITs, US Equity, Intl Equity, Emerging Mkts
  const assetVol = [0.04, 0.06, 0.14, 0.16, 0.18, 0.24];
  const corr = [
    [1.0, 0.75, 0.1, 0.05, 0.0, -0.05],
    [0.75, 1.0, 0.2, 0.15, 0.1, 0.05],
    [0.1, 0.2, 1.0, 0.55, 0.45, 0.35],
    [0.05, 0.15, 0.55, 1.0, 0.7, 0.55],
    [0.0, 0.1, 0.45, 0.7, 1.0, 0.65],
    [-0.05, 0.05, 0.35, 0.55, 0.65, 1.0],
  ];
  const n = assetReturn.length;
  const cov = assetReturn.map((_, i) => assetReturn.map((__, j) => assetVol[i] * assetVol[j] * corr[i][j]));
  // Seeded LCG: Math.random() cannot be seeded in the browser
  let state = 42;
  const rng = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return (state >>> 8) / 16777216;
  };
  return Array.from({ length: 500 }, (_, k) => {
    // Random weights on the simplex; every other portfolio is concentrated in a few assets
    const sharpness = k % 2 === 0 ? 1 : 2.5;
    const draws = Array.from({ length: n }, () => Math.pow(-Math.log(1 - rng()), sharpness));
    const total = draws.reduce((a, b) => a + b, 0);
    const w = draws.map((x) => x / total);
    let variance = 0;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) variance += w[i] * w[j] * cov[i][j];
    return { [RISK]: Math.sqrt(variance), [RETURN]: w.reduce((s, x, i) => s + x * assetReturn[i], 0) };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[RISK]) && Number.isFinite(d[RETURN]));
const sharpeOf = (d) => (d[RETURN] - RISK_FREE_RATE) / d[RISK];

// Efficient frontier: portfolios no other portfolio beats on both risk and return
const byRisk = [...rows].sort((a, b) => a[RISK] - b[RISK]);
const frontier = [];
byRisk.forEach((d) => {
  if (frontier.length === 0 || d[RETURN] > frontier[frontier.length - 1][RETURN]) frontier.push(d);
});
const minVariance = frontier[0];
const tangency = rows.reduce((best, d) => (sharpeOf(d) > sharpeOf(best) ? d : best));

// Capital market line: from the risk-free rate through the tangency portfolio
const cmlEnd = Math.max(...rows.map((d) => d[RISK])) * 1.05;
const capitalMarketLine = [
  { x: 0, y: RISK_FREE_RATE },
  { x: cmlEnd, y: RISK_FREE_RATE + sharpeOf(tangency) * cmlEnd },
];

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const sharpe = rows.map(sharpeOf);
const sharpeLo = Math.min(...sharpe);
const sharpeHi = Math.max(...sharpe);
const sharpeColors = sharpe.map((s) => rampAt(t.seqMarks, (s - sharpeLo) / (sharpeHi - sharpeLo)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Title scaled to its length (prompts/plot-generator.md)
const TITLE = "6-Asset Portfolio Universe · frontier-efficient · javascript · chartjs · anyplot.ai";
const TITLE_FONT_SIZE = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

const percent = (value) => `${Math.round(value * 100)}%`;

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Random Portfolios (color = Sharpe ratio, low → high)",
        data: rows.map((d) => ({ x: d[RISK], y: d[RETURN] })),
        pointBackgroundColor: sharpeColors,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1,
        pointRadius: 5.5,
        pointHoverRadius: 6,
        showLine: false,
        order: 5,
      },
      {
        label: "Efficient Frontier",
        data: frontier.map((d) => ({ x: d[RISK], y: d[RETURN] })),
        borderColor: t.palette[0],
        borderWidth: 4.5,
        pointRadius: 0,
        pointStyle: "line",
        showLine: true,
        cubicInterpolationMode: "monotone",
        order: 3,
      },
      {
        label: "Capital Market Line",
        data: capitalMarketLine,
        borderColor: t.ink,
        borderWidth: 2.5,
        borderDash: [10, 6],
        pointRadius: 0,
        pointStyle: "line",
        showLine: true,
        order: 4,
      },
      {
        label: "Min Variance Portfolio",
        data: [{ x: minVariance[RISK], y: minVariance[RETURN] }],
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
        data: [{ x: tangency[RISK], y: tangency[RETURN] }],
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
        labels: { color: t.inkSoft, font: { size: 14 }, usePointStyle: true, boxWidth: 14, padding: 16 },
      },
    },
    scales: {
      x: {
        beginAtZero: true,
        title: { display: true, text: RISK, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: percent },
        grid: { color: t.grid },
      },
      y: {
        beginAtZero: true,
        title: { display: true, text: RETURN, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: percent },
        grid: { color: t.grid },
      },
    },
  },
});
