// anyplot.ai
// diagnostic-regression-panel: Regression Diagnostic Panel (Four-Plot Display)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";

// --- Deterministic PRNG (LCG) + Box-Muller normal draws ---------------------
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
function randNormal() {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// --- Inverse standard-normal CDF (Acklam's rational approximation) ---------
function probit(p) {
  const a = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2, 1.38357751867269e2, -3.066479806614716e1, 2.506628277459239];
  const b = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2, 6.680131188771972e1, -1.328068155288572e1];
  const c = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
  const d = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996, 3.754408661907416];
  const plow = 0.02425;
  const phigh = 1 - plow;
  if (p < plow) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p <= phigh) {
    const q = p - 0.5;
    const r = q * q;
    return ((((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  }
  const q = Math.sqrt(-2 * Math.log(1 - p));
  return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
}

// --- LOWESS smoother: tricube-weighted local linear regression -------------
function lowess(xs, ys, fracSpan, gridSize) {
  const n = xs.length;
  const order = xs.map((_, i) => i).sort((i, j) => xs[i] - xs[j]);
  const sx = order.map((i) => xs[i]);
  const sy = order.map((i) => ys[i]);
  const bandwidth = Math.max(2, Math.round(fracSpan * n));
  const xmin = sx[0];
  const xmax = sx[n - 1];
  const grid = [];
  for (let g = 0; g < gridSize; g++) grid.push(xmin + ((xmax - xmin) * g) / (gridSize - 1));
  return grid.map((x0) => {
    const dists = sx.map((xi) => Math.abs(xi - x0));
    const h = [...dists].sort((p, q) => p - q)[Math.min(bandwidth, n - 1)] || 1e-6;
    let sw = 0;
    let swx = 0;
    let swy = 0;
    let swxx = 0;
    let swxy = 0;
    for (let i = 0; i < n; i++) {
      const u = dists[i] / h;
      if (u >= 1) continue;
      const w = (1 - u * u * u) ** 3;
      sw += w;
      swx += w * sx[i];
      swy += w * sy[i];
      swxx += w * sx[i] * sx[i];
      swxy += w * sx[i] * sy[i];
    }
    const denom = sw * swxx - swx * swx;
    let slope = 0;
    let intercept = swy / sw;
    if (Math.abs(denom) > 1e-9) {
      slope = (sw * swxy - swx * swy) / denom;
      intercept = (swy - slope * swx) / sw;
    }
    return { x: x0, y: intercept + slope * x0 };
  });
}

// Columns: set these to your data's column names
const FITTED = "Fitted values"; // role: fitted
const RESIDUALS = "Residuals"; // role: residuals
const STD_RESIDUALS = "Standardized residuals"; // role: std_residuals
const LEVERAGE = "Leverage"; // role: leverage
const COOKS_D = "Cook's distance"; // role: cooks_d

// Data: simulate a fitted regression with mild non-linearity,
// heteroscedastic noise, and a few high-leverage / high-influence points
const n = 120;
const x = [];
for (let i = 0; i < n; i++) x.push(rand() * 10);
x[n - 2] = 12.4; // high-leverage points (sparse, far from the predictor mean)
x[n - 1] = -2.6;

const y = x.map((xi) => {
  const trueSignal = 5 + 2.2 * xi + 0.18 * xi * xi; // mild curvature the linear fit misses
  const noiseScale = 1 + 0.35 * Math.abs(xi); // heteroscedastic spread
  return trueSignal + randNormal() * noiseScale;
});
y[10] += 19; // outliers that become influential once combined with leverage
y[45] -= 16;

// --- Simple OLS fit: y = b0 + b1 * x ----------------------------------------
const xbar = x.reduce((s, v) => s + v, 0) / n;
const ybar = y.reduce((s, v) => s + v, 0) / n;
const sxx = x.reduce((s, xi) => s + (xi - xbar) ** 2, 0);
const sxy = x.reduce((s, xi, i) => s + (xi - xbar) * (y[i] - ybar), 0);
const b1 = sxy / sxx;
const b0 = ybar - b1 * xbar;

const fitted = x.map((xi) => b0 + b1 * xi);
const residuals = y.map((yi, i) => yi - fitted[i]);
const p = 2; // estimated parameters (intercept + slope)
const rss = residuals.reduce((s, r) => s + r * r, 0);
const sigma = Math.sqrt(rss / (n - p));

const leverage = x.map((xi) => 1 / n + (xi - xbar) ** 2 / sxx);
const stdResiduals = residuals.map((r, i) => r / (sigma * Math.sqrt(1 - leverage[i])));
const cooksD = stdResiduals.map((sr, i) => (sr * sr * leverage[i]) / ((1 - leverage[i]) * p));

const data = x.map((_, i) => ({
  [FITTED]: fitted[i],
  [RESIDUALS]: residuals[i],
  [STD_RESIDUALS]: stdResiduals[i],
  [LEVERAGE]: leverage[i],
  [COOKS_D]: cooksD[i],
}));

// Plot: reads only data and the constants above
const N = data.length;
const P = 2; // estimated parameters of the simple linear fit
const fittedV = data.map((d) => d[FITTED]);
const residualsV = data.map((d) => d[RESIDUALS]);
const stdV = data.map((d) => d[STD_RESIDUALS]);
const leverageV = data.map((d) => d[LEVERAGE]);
const cooksV = data.map((d) => d[COOKS_D]);
const sqrtAbsStd = stdV.map((r) => Math.sqrt(Math.abs(r)));

// The 3 most influential observations (highest Cook's distance) — labeled in every panel
const topInfluential = cooksV
  .map((d, i) => [d, i])
  .sort((a, b) => b[0] - a[0])
  .slice(0, 3)
  .map(([, i]) => i);

// Q-Q coordinates: sort standardized residuals, pair with theoretical normal quantiles
const qqOrder = stdV.map((_, i) => i).sort((i, j) => stdV[i] - stdV[j]);
const qqByIndex = new Array(N);
qqOrder.forEach((origIdx, rank) => {
  const pval = (rank + 0.5) / N;
  qqByIndex[origIdx] = { x: probit(pval), y: stdV[origIdx] };
});
const qqTheoretical = qqByIndex.map((pt) => pt.x);
const qqMin = Math.min(...qqTheoretical);
const qqMax = Math.max(...qqTheoretical);

// Cook's distance contours for the Residuals-vs-Leverage panel
const axisYMax = Math.ceil(Math.max(...stdV.map(Math.abs)) + 0.5); // headroom so markers never clip the frame
const contourClip = axisYMax; // contours run to the frame, where they leave the plot
const contourStart = (D) => (D * P) / (D * P + contourClip * contourClip); // leverage where a contour enters the frame
// The axis reaches past the D=1.0 contour's entry so both contours are drawn and identifiable
const leverageAxisMax = Math.max(Math.max(...leverageV) * 1.35, contourStart(1.0) * 1.7);
function cookContour(D) {
  const hMin = contourStart(D);
  const steps = 40;
  const pos = [];
  for (let i = 0; i <= steps; i++) {
    const h = hMin + ((leverageAxisMax - hMin) * i) / steps;
    if (h <= 0 || h >= 1) continue;
    pos.push({ x: h, y: Math.min(Math.sqrt((D * P * (1 - h)) / h), contourClip) });
  }
  return { pos, neg: pos.map((pt) => ({ x: pt.x, y: -pt.y })) };
}
const cook05 = cookContour(0.5);
const cook10 = cookContour(1.0);

// --- Consistent scatter marker styling across all four subplots ------------
const POINT_STYLE = {
  backgroundColor: t.palette[0],
  borderColor: t.pageBg,
  borderWidth: 1.5,
  radius: 7,
  hoverRadius: 7,
};
const SMOOTH_COLOR = t.palette[1];
const REFERENCE_COLOR = t.ink;
const CONTOUR_COLOR = t.amber;

// --- Point-label plugin: draws "#idx" next to the top-influence points -----
// Tries a few placements around each point and keeps the first whose text box
// clears the chart area edges, every marker and the labels already placed.
const LABEL_OFFSETS = [[12, -16], [-12, -16], [12, 18], [-12, 18], [0, -28], [0, 30], [26, 0], [-26, 0]];
function labelPlugin(getPoints) {
  return {
    id: "anyplotPointLabels",
    afterDatasetsDraw(chart) {
      const { ctx, scales, chartArea } = chart;
      const marks = chart.getDatasetMeta(0).data.map((el) => ({ x: el.x, y: el.y }));
      const placed = [];
      ctx.save();
      ctx.font = "600 20px " + FONT;
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      // Sample every overlay line (zero line, smoothers, contours) so a point label can keep clear of it
      const linePts = [];
      chart.data.datasets.forEach((ds, di) => {
        if (di === 0) return;
        const els = chart.getDatasetMeta(di).data;
        for (let k = 0; k < els.length - 1; k++) {
          const steps = Math.max(1, Math.ceil(Math.hypot(els[k + 1].x - els[k].x, els[k + 1].y - els[k].y) / 4));
          for (let s = 0; s <= steps; s++) linePts.push({ x: els[k].x + ((els[k + 1].x - els[k].x) * s) / steps, y: els[k].y + ((els[k + 1].y - els[k].y) * s) / steps });
        }
      });
      getPoints().forEach(({ x, y, label, onLine }) => {
        const px = scales.x.getPixelForValue(x);
        const py = scales.y.getPixelForValue(y);
        const w = ctx.measureText(label).width;
        const boxes = LABEL_OFFSETS.map(([dx, dy]) => {
          const left = dx < 0 ? px + dx - w : dx === 0 ? px - w / 2 : px + dx;
          return { left, right: left + w, top: py + dy - 11, bottom: py + dy + 11 };
        });
        const inside = (b) => b.left >= chartArea.left && b.right <= chartArea.right && b.top >= chartArea.top && b.bottom <= chartArea.bottom;
        const hitsMark = (b) => marks.some((m) => m.x > b.left - 8 && m.x < b.right + 8 && m.y > b.top - 8 && m.y < b.bottom + 8);
        const hitsLabel = (b) => placed.some((q) => b.left < q.right + 4 && b.right > q.left - 4 && b.top < q.bottom + 2 && b.bottom > q.top - 2);
        const hitsLine = (b) => !onLine && linePts.some((m) => m.x > b.left - 5 && m.x < b.right + 5 && m.y > b.top - 5 && m.y < b.bottom + 5);
        const box =
          boxes.find((b) => inside(b) && !hitsMark(b) && !hitsLine(b) && !hitsLabel(b)) ||
          boxes.find((b) => inside(b) && !hitsLine(b) && !hitsLabel(b)) ||
          boxes.find((b) => inside(b) && !hitsMark(b) && !hitsLabel(b)) ||
          boxes.find((b) => inside(b) && !hitsLabel(b)) ||
          boxes[0];
        placed.push(box);
        ctx.fillText(label, box.left, (box.top + box.bottom) / 2);
      });
      ctx.restore();
    },
  };
}

// --- Shared chrome for every subplot ----------------------------------------
function baseOptions(panelTitle, xLabel, yLabel, extraScales) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 8 },
    plugins: {
      legend: { display: false },
      title: { display: true, text: panelTitle, color: t.ink, font: { size: 24, weight: "600", family: FONT }, padding: { bottom: 12 } },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 15, family: FONT } },
        grid: { color: t.grid },
        title: { display: true, text: xLabel, color: t.ink, font: { size: 17, family: FONT } },
        ...(extraScales?.x || {}),
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 15, family: FONT } },
        grid: { color: t.grid },
        title: { display: true, text: yLabel, color: t.ink, font: { size: 17, family: FONT } },
        ...(extraScales?.y || {}),
      },
    },
  };
}

// --- Mount: shared title above a 2x2 grid of independent Chart.js charts ---
const root = document.createElement("div");
document.getElementById("container").appendChild(root);
root.style.display = "flex";
root.style.flexDirection = "column";
root.style.width = "100%";
root.style.height = "100%";
root.style.backgroundColor = t.pageBg;

const titleEl = document.createElement("div");
titleEl.textContent = "diagnostic-regression-panel · javascript · chartjs · anyplot.ai";
titleEl.style.textAlign = "center";
titleEl.style.color = t.ink;
titleEl.style.fontFamily = FONT;
titleEl.style.fontWeight = "700";
titleEl.style.fontSize = "30px";
titleEl.style.padding = "22px 0 10px 0";
root.appendChild(titleEl);

const grid = document.createElement("div");
grid.style.flex = "1 1 auto";
grid.style.display = "grid";
grid.style.gridTemplateColumns = "1fr 1fr";
grid.style.gridTemplateRows = "1fr 1fr";
grid.style.columnGap = "6px";
grid.style.rowGap = "6px";
grid.style.minHeight = "0";
grid.style.padding = "0 18px 18px 18px";
root.appendChild(grid);

function addCanvas() {
  const cell = document.createElement("div");
  cell.style.position = "relative";
  cell.style.minWidth = "0";
  cell.style.minHeight = "0";
  grid.appendChild(cell);
  const canvas = document.createElement("canvas");
  cell.appendChild(canvas);
  return canvas;
}

// --- Panel 1: Residuals vs Fitted -------------------------------------------
const fittedMin = Math.min(...fittedV);
const fittedMax = Math.max(...fittedV);
const lowess1 = lowess(fittedV, residualsV, 0.6, 40);
new Chart(addCanvas(), {
  type: "scatter",
  data: {
    datasets: [
      { data: fittedV.map((f, i) => ({ x: f, y: residualsV[i] })), ...POINT_STYLE, showLine: false },
      { data: [{ x: fittedMin, y: 0 }, { x: fittedMax, y: 0 }], showLine: true, borderColor: REFERENCE_COLOR, borderWidth: 2, borderDash: [8, 5], pointRadius: 0 },
      { data: lowess1, showLine: true, borderColor: SMOOTH_COLOR, borderWidth: 3.5, pointRadius: 0, tension: 0.25 },
    ],
  },
  options: baseOptions("Residuals vs Fitted", FITTED, RESIDUALS),
  plugins: [labelPlugin(() => topInfluential.map((i) => ({ x: fittedV[i], y: residualsV[i], label: `#${i}` })))],
});

// --- Panel 2: Normal Q-Q -----------------------------------------------------
new Chart(addCanvas(), {
  type: "scatter",
  data: {
    datasets: [
      { data: qqByIndex.map((pt) => ({ x: pt.x, y: pt.y })), ...POINT_STYLE, showLine: false },
      { data: [{ x: qqMin, y: qqMin }, { x: qqMax, y: qqMax }], showLine: true, borderColor: REFERENCE_COLOR, borderWidth: 2, borderDash: [8, 5], pointRadius: 0 },
    ],
  },
  options: baseOptions("Normal Q-Q", "Theoretical quantiles", STD_RESIDUALS),
  plugins: [labelPlugin(() => topInfluential.map((i) => ({ x: qqByIndex[i].x, y: qqByIndex[i].y, label: `#${i}` })))],
});

// --- Panel 3: Scale-Location --------------------------------------------------
const lowess3 = lowess(fittedV, sqrtAbsStd, 0.6, 40);
new Chart(addCanvas(), {
  type: "scatter",
  data: {
    datasets: [
      { data: fittedV.map((f, i) => ({ x: f, y: sqrtAbsStd[i] })), ...POINT_STYLE, showLine: false },
      { data: lowess3, showLine: true, borderColor: SMOOTH_COLOR, borderWidth: 3.5, pointRadius: 0, tension: 0.25 },
    ],
  },
  options: baseOptions("Scale-Location", FITTED, `√|${STD_RESIDUALS}|`, { y: { min: 0 } }),
  plugins: [labelPlugin(() => topInfluential.map((i) => ({ x: fittedV[i], y: sqrtAbsStd[i], label: `#${i}` })))],
});

// --- Panel 4: Residuals vs Leverage (with Cook's distance contours) --------
new Chart(addCanvas(), {
  type: "scatter",
  data: {
    datasets: [
      { data: leverageV.map((h, i) => ({ x: h, y: stdV[i] })), ...POINT_STYLE, showLine: false },
      { data: cook05.pos, showLine: true, borderColor: CONTOUR_COLOR, borderWidth: 2, borderDash: [6, 4], pointRadius: 0, tension: 0.15 },
      { data: cook05.neg, showLine: true, borderColor: CONTOUR_COLOR, borderWidth: 2, borderDash: [6, 4], pointRadius: 0, tension: 0.15 },
      { data: cook10.pos, showLine: true, borderColor: CONTOUR_COLOR, borderWidth: 2.5, pointRadius: 0, tension: 0.15 },
      { data: cook10.neg, showLine: true, borderColor: CONTOUR_COLOR, borderWidth: 2.5, pointRadius: 0, tension: 0.15 },
    ],
  },
  options: baseOptions("Residuals vs Leverage", LEVERAGE, STD_RESIDUALS, {
    x: { min: 0, max: leverageAxisMax },
    y: { min: -axisYMax, max: axisYMax },
  }),
  plugins: [
    labelPlugin(() => {
      const mid05 = cook05.pos[Math.floor(cook05.pos.length * 0.6)];
      const mid10 = cook10.pos[Math.floor(cook10.pos.length * 0.6)];
      return [
        ...topInfluential.map((i) => ({ x: leverageV[i], y: stdV[i], label: `#${i}` })),
        { x: mid05.x, y: mid05.y, label: "D=0.5", onLine: true },
        { x: mid10.x, y: mid10.y, label: "D=1.0", onLine: true },
      ];
    }),
  ],
});
