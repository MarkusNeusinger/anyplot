// anyplot.ai
// diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Fixed-seed LCG: the browser has no seeded RNG.
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

const P = 2; // fitted parameters of the linear model: intercept + slope

function normInv(prob) {
  // Acklam's rational approximation of the inverse standard normal CDF.
  const a = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2, 1.383577518672690e2, -3.066479806614716e1, 2.506628277459239e0];
  const b = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2, 6.680131188771972e1, -1.328068155288572e1];
  const c = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838e0, -2.549732539343734e0, 4.374664141464968e0, 2.938163982698783e0];
  const d = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996e0, 3.754408661907416e0];
  const pLow = 0.02425;
  if (prob < pLow) {
    const q = Math.sqrt(-2 * Math.log(prob));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
      ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (prob <= 1 - pLow) {
    const q = prob - 0.5;
    const r = q * q;
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q /
      (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  }
  const q = Math.sqrt(-2 * Math.log(1 - prob));
  return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
    ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
}

// Cleveland LOWESS (degree-1, tricube weights, no robustness iterations) -----------
function lowess(xs, ys, frac) {
  const bandwidth = Math.max(3, Math.round(frac * xs.length));
  return xs.map((x0) => {
    const dist = xs.map((x) => Math.abs(x - x0));
    const h = [...dist].sort((a, b) => a - b)[bandwidth - 1] || 1;
    let sw = 0;
    let swx = 0;
    let swy = 0;
    let swxx = 0;
    let swxy = 0;
    for (let i = 0; i < xs.length; i++) {
      const u = Math.min(dist[i] / h, 1);
      const w = (1 - u ** 3) ** 3;
      sw += w;
      swx += w * xs[i];
      swy += w * ys[i];
      swxx += w * xs[i] * xs[i];
      swxy += w * xs[i] * ys[i];
    }
    const denom = sw * swxx - swx * swx;
    const localSlope = denom !== 0 ? (sw * swxy - swx * swy) / denom : 0;
    const localIntercept = (swy - localSlope * swx) / sw;
    return localIntercept + localSlope * x0;
  });
}
function smoothCurve(xs, ys) {
  const smoothed = lowess(xs, ys, 0.6);
  return xs
    .map((x, i) => [x, smoothed[i]])
    .sort((a, b) => a[0] - b[0]);
}

function cookContour(cooksLevel, hMin, hMax) {
  const steps = 40;
  const pos = [];
  for (let k = 0; k <= steps; k++) {
    const h = hMin + ((hMax - hMin) * k) / steps;
    const e = Math.sqrt((cooksLevel * P * (1 - h)) / h);
    pos.push([h, e]);
  }
  const neg = pos.map(([h, e]) => [h, -e]);
  return { pos, neg };
}

// Columns: set these to your data's column names
const FITTED = "Fitted values"; // role: fitted
const RESIDUALS = "Residuals"; // role: residuals
const STD_RESIDUALS = "Standardized Residuals"; // role: std_residuals
const LEVERAGE = "Leverage"; // role: leverage
const COOKS_D = "Cook's distance"; // role: cooks_d

// Data: a field trial (fertilizer kg/ha -> yield t/ha) whose yield flattens at high
// rates and scatters more there; a straight-line fit leaves curvature and uneven
// spread for the diagnostics to reveal. One row per observation.
const data = (() => {
  const rand = lcg(20260905);
  const trial = Array.from({ length: 90 }, () => {
    const x = 10 + 190 * rand();
    const noiseSd = 0.4 + 0.012 * x;
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    const trueYield = 2.5 + 0.055 * x - 0.00016 * x * x; // diminishing returns
    return { x, y: trueYield + z * noiseSd };
  });
  const m = trial.length;
  const meanX = trial.reduce((a, r) => a + r.x, 0) / m;
  const meanY = trial.reduce((a, r) => a + r.y, 0) / m;
  const sxx = trial.reduce((a, r) => a + (r.x - meanX) ** 2, 0);
  const sxy = trial.reduce((a, r) => a + (r.x - meanX) * (r.y - meanY), 0);
  const slope = sxy / sxx;
  const intercept = meanY - slope * meanX;
  const fit = trial.map((r) => intercept + slope * r.x);
  const res = trial.map((r, i) => r.y - fit[i]);
  const lev = trial.map((r) => 1 / m + (r.x - meanX) ** 2 / sxx);
  const sigma = Math.sqrt(res.reduce((a, r) => a + r * r, 0) / (m - P));
  return trial.map((r, i) => {
    const std = res[i] / (sigma * Math.sqrt(1 - lev[i]));
    return {
      [FITTED]: fit[i],
      [RESIDUALS]: res[i],
      [STD_RESIDUALS]: std,
      [LEVERAGE]: lev[i],
      [COOKS_D]: (std * std * lev[i]) / (P * (1 - lev[i])),
    };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [FITTED, RESIDUALS, STD_RESIDUALS, LEVERAGE, COOKS_D].every((c) => d[c] != null));
const n = rows.length;
const fitted = rows.map((d) => d[FITTED]);
const residuals = rows.map((d) => d[RESIDUALS]);
const stdResiduals = rows.map((d) => d[STD_RESIDUALS]);
const leverage = rows.map((d) => d[LEVERAGE]);
const cooksD = rows.map((d) => d[COOKS_D]);
const sqrtAbsStdResiduals = stdResiduals.map((e) => Math.sqrt(Math.abs(e)));

const influentialRank = [...cooksD.keys()].sort((a, b) => cooksD[b] - cooksD[a]).slice(0, 3);
const influential = new Set(influentialRank);
// Label placement by left-to-right order within a panel: influential points often sit
// almost on top of each other, so their labels go to different sides.
const LABEL_PLACEMENT = [
  { align: "center", x: 0, y: -14 },
  { align: "center", x: 0, y: 24 },
  { align: "center", x: 0, y: -14 },
];

// Normal Q-Q: theoretical quantiles aligned back to each observation's own index,
// so the same 3 influential observations can be labeled consistently in every panel.
const rankOf = [...stdResiduals.keys()].sort((a, b) => stdResiduals[a] - stdResiduals[b]);
const theoreticalQ = new Array(n);
rankOf.forEach((obsIdx, rank) => {
  theoreticalQ[obsIdx] = normInv((rank + 0.5) / n);
});

// --- Shared point styling across all four subplots --------------------------------
const MARKER_RADIUS = 4.5;
function scatterPoints(xs, ys) {
  const byX = influentialRank.slice().sort((a, b) => xs[a] - xs[b]);
  return xs.map((x, i) => {
    const point = { x, y: ys[i] };
    if (influential.has(i)) {
      point.marker = { symbol: "diamond", radius: MARKER_RADIUS + 1.5, fillColor: t.palette[4], lineColor: t.pageBg, lineWidth: 1 };
      point.dataLabels = {
        enabled: true,
        format: `#${i}`,
        ...LABEL_PLACEMENT[byX.indexOf(i)],
        style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: `3px ${t.pageBg}` },
      };
    }
    return point;
  });
}
const BASE_MARKER = { symbol: "diamond", radius: MARKER_RADIUS, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 };

// --- Shared chart chrome ------------------------------------------------------------
const ZERO_LINE = { value: 0, color: t.inkSoft, dashStyle: "Dash", width: 1.5, zIndex: 2 };
const TITLE_STYLE = { color: t.ink, fontSize: "18px", fontWeight: "600" };
const AXIS_CHROME = { gridLineColor: t.grid, gridLineWidth: 1, lineColor: t.inkSoft, tickColor: t.inkSoft,
                      tickWidth: 1, labels: { style: { color: t.inkSoft, fontSize: "14px" } } };
const axisTitle = (text) => ({ text, style: { color: t.inkSoft, fontSize: "16px" } });
const CHROME = {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false,
           spacing: [10, 14, 10, 10], style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false },
                 scatter: { dataLabels: { allowOverlap: true, crop: false, overflow: "allow" } } },
  tooltip: {
    enabled: true,
    formatter: function () {
      const xTitle = this.series.xAxis.options.title.text;
      const yTitle = this.series.yAxis.options.title.text;
      return `${xTitle}: ${this.x.toFixed(2)}<br/>${yTitle}: ${this.y.toFixed(2)}`;
    },
  },
};

// Panel 1 — Residuals vs Fitted: reveals non-linearity + heteroscedasticity ---------
const panel1 = {
  ...CHROME,
  title: { text: "Residuals vs Fitted", style: TITLE_STYLE, margin: 12 },
  xAxis: { ...AXIS_CHROME, title: axisTitle(FITTED) },
  yAxis: { ...AXIS_CHROME, title: axisTitle(RESIDUALS), plotLines: [ZERO_LINE] },
};
panel1.series = [
  { name: "LOWESS", type: "spline", data: smoothCurve(fitted, residuals),
    color: t.palette[2], lineWidth: 2.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: RESIDUALS, data: scatterPoints(fitted, residuals), marker: BASE_MARKER },
];

// Panel 2 — Normal Q-Q: standardized residuals vs theoretical normal quantiles -----
const panel2 = {
  ...CHROME,
  title: { text: "Normal Q-Q", style: TITLE_STYLE, margin: 12 },
  xAxis: { ...AXIS_CHROME, title: axisTitle("Theoretical Quantiles") },
  yAxis: { ...AXIS_CHROME, title: axisTitle(STD_RESIDUALS) },
};
const qMin = Math.min(...theoreticalQ, ...stdResiduals);
const qMax = Math.max(...theoreticalQ, ...stdResiduals);
panel2.series = [
  { name: "45° reference", type: "line", data: [[qMin, qMin], [qMax, qMax]],
    color: t.inkSoft, dashStyle: "Dash", lineWidth: 1.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: "Std. Residuals", data: scatterPoints(theoreticalQ, stdResiduals), marker: BASE_MARKER },
];

// Panel 3 — Scale-Location: spread of residuals across the fitted range -------------
const panel3 = {
  ...CHROME,
  title: { text: "Scale-Location", style: TITLE_STYLE, margin: 12 },
  xAxis: { ...AXIS_CHROME, title: axisTitle(FITTED) },
  yAxis: { ...AXIS_CHROME, title: axisTitle(`√|${STD_RESIDUALS}|`) },
};
panel3.series = [
  { name: "LOWESS", type: "spline", data: smoothCurve(fitted, sqrtAbsStdResiduals),
    color: t.palette[2], lineWidth: 2.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: "√|Std. Resid.|", data: scatterPoints(fitted, sqrtAbsStdResiduals), marker: BASE_MARKER },
];

// Panel 4 — Residuals vs Leverage: Cook's distance contours flag influence ----------
// The y-range follows the data; the Cook's contours run off the plot area and are clipped.
const Y_LIMIT = Math.ceil(Math.max(...stdResiduals.map(Math.abs)) * 1.5);
const panel4 = {
  ...CHROME,
  title: { text: "Residuals vs Leverage", style: TITLE_STYLE, margin: 12 },
  xAxis: { ...AXIS_CHROME, title: axisTitle(LEVERAGE) },
  yAxis: { ...AXIS_CHROME, title: axisTitle(STD_RESIDUALS), min: -Y_LIMIT, max: Y_LIMIT, plotLines: [ZERO_LINE] },
};
const hMin = Math.min(...leverage) * 0.55;
const hMax = Math.min(0.96, Math.max(...leverage) * 1.4);
const cook05 = cookContour(0.5, hMin, hMax);
const cook10 = cookContour(1.0, hMin, hMax);
// Label text always renders in the high-contrast ink color (never the line's own
// accent hue — amber-on-cream fails legibility) with a page-bg halo, and each
// label gets a forced y-offset so the two contour labels never crowd each other
// even where the D=0.5 and D=1.0 curves converge near the right edge.
function labelLast(curve, text, yOffset) {
  const points = curve.map(([h, e]) => [h, e]);
  const last = points.length - 1;
  points[last] = {
    x: points[last][0],
    y: points[last][1],
    dataLabels: { enabled: true, format: text, align: "left", x: 6, y: yOffset,
                  style: { color: t.ink, fontSize: "14px", fontWeight: "700" },
                  textOutline: `3px ${t.pageBg}` },
  };
  return points;
}
panel4.series = [
  { name: "Cook's D = 0.5", type: "line", data: labelLast(cook05.pos, "0.5", 14),
    color: t.inkSoft, dashStyle: "ShortDash", lineWidth: 1.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: "Cook's D = 0.5 (neg)", type: "line", data: cook05.neg,
    color: t.inkSoft, dashStyle: "ShortDash", lineWidth: 1.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: "Cook's D = 1.0", type: "line", data: labelLast(cook10.pos, "1.0", -12),
    color: t.amber, dashStyle: "ShortDash", lineWidth: 1.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: "Cook's D = 1.0 (neg)", type: "line", data: cook10.neg,
    color: t.amber, dashStyle: "ShortDash", lineWidth: 1.5, marker: { enabled: false }, enableMouseTracking: false },
  { name: RESIDUALS, data: scatterPoints(leverage, stdResiduals), marker: BASE_MARKER },
];

// --- Layout: shared header + 2x2 grid of independently-mounted Highcharts panels ---
const root = document.getElementById("container");

const header = document.createElement("div");
header.style.cssText = `padding:18px 24px 4px; font-size:22px; font-weight:600; color:${t.ink}; font-family:inherit;`;
header.textContent = "diagnostic-regression-panel · javascript · highcharts · anyplot.ai";
root.appendChild(header);

const grid = document.createElement("div");
grid.style.cssText =
  "display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; " +
  "gap:16px; margin:4px 20px 20px; height:calc(100% - 62px);";
root.appendChild(grid);

const panelIds = ["panel-resid-fitted", "panel-qq", "panel-scale-location", "panel-resid-leverage"];
panelIds.forEach((id) => {
  const cell = document.createElement("div");
  cell.id = id;
  grid.appendChild(cell);
});

Highcharts.chart("panel-resid-fitted", panel1);
Highcharts.chart("panel-qq", panel2);
Highcharts.chart("panel-scale-location", panel3);
Highcharts.chart("panel-resid-leverage", panel4);
