// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS; // Imprint palette: t.palette[i] per compound

// Constants
// 4-parameter logistic (4PL) sigmoid, the model every curve is fitted with
function fourPL(c, bot, top, ec50, hill) {
  return bot + (top - bot) / (1 + Math.pow(ec50 / c, hill));
}

// Columns: set these to your data's column names
const CONCENTRATION = "Concentration (M)";  // role: concentration
const RESPONSE = "Response (%)";  // role: response
const COMPOUND = "Compound";  // role: compound
const SEM = "SEM (%)";  // role: response_sem

// Data: replace this block with your own records, one object per row
const data = (() => {
  // seeded LCG so the sample is reproducible
  let seed = 42;
  const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 0x100000000; };
  const randN = () => Math.sqrt(-2 * Math.log(rand() + 1e-15)) * Math.cos(2 * Math.PI * rand());
  const compounds = [
    { name: "Compound A", bot: 3, top: 96, ec50: 5e-8, hill: 1.5 },
    { name: "Compound B", bot: 5, top: 85, ec50: 7e-7, hill: 1.1 },
  ];
  const rows = [];
  compounds.forEach((cpd) => {
    for (let i = 0; i < 10; i++) {
      const c = Math.pow(10, -9 + (5 * i) / 9);
      rows.push({
        [CONCENTRATION]: c,
        [RESPONSE]: fourPL(c, cpd.bot, cpd.top, cpd.ec50, cpd.hill) + randN() * 2.8,
        [COMPOUND]: cpd.name,
        [SEM]: 1.5 + rand() * 2.5,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const compounds = [...new Set(data.map((d) => d[COMPOUND]))];
const concs = data.map((d) => d[CONCENTRATION]).filter((v) => v != null);
const lo = Math.log10(Math.min(...concs));
const hi = Math.log10(Math.max(...concs));

// Fit the 4PL curve by pattern search on the squared error (bottom, top, log10 EC50, Hill slope)
function fit4PL(pts) {
  const rs = pts.map((p) => p.r).sort((a, b) => a - b);
  const logs = pts.map((p) => Math.log10(p.c)).sort((a, b) => a - b);
  let best = [rs[0], rs[rs.length - 1], logs[Math.floor(logs.length / 2)], 1];
  let step = [10, 10, 1, 0.5];
  const sse = (q) => pts.reduce((s, p) => s + Math.pow(p.r - fourPL(p.c, q[0], q[1], Math.pow(10, q[2]), q[3]), 2), 0);
  let bestErr = sse(best);
  for (let it = 0; it < 600; it++) {
    let improved = false;
    for (let k = 0; k < 4; k++) {
      for (const sign of [-1, 1]) {
        const trial = best.slice();
        trial[k] += sign * step[k];
        if (trial[3] < 0.2) continue;
        const err = sse(trial);
        if (err < bestErr) { best = trial; bestErr = err; improved = true; }
      }
    }
    if (!improved) step = step.map((s) => s * 0.7);
  }
  return { bot: best[0], top: best[1], ec50: Math.pow(10, best[2]), hill: best[3] };
}

const series = compounds.map((name, i) => {
  const pts = data
    .filter((d) => d[COMPOUND] === name && d[CONCENTRATION] != null && d[RESPONSE] != null)
    .map((d) => ({ c: d[CONCENTRATION], r: d[RESPONSE], sem: d[SEM] ?? 0 }));
  return { name, color: t.palette[i], pts, ...fit4PL(pts) };
});

// Gradient of the 4PL response with respect to (bottom, top, log10 EC50, Hill slope)
function gradient(c, cpd) {
  const q = [cpd.bot, cpd.top, Math.log10(cpd.ec50), cpd.hill];
  const f = (p) => fourPL(c, p[0], p[1], Math.pow(10, p[2]), p[3]);
  return q.map((_, k) => {
    const h = 1e-5 * Math.max(1, Math.abs(q[k]));
    const up = q.slice(); up[k] += h;
    const dn = q.slice(); dn[k] -= h;
    return (f(up) - f(dn)) / (2 * h);
  });
}

// Inverse of a small square matrix by Gauss-Jordan elimination with partial pivoting
function invert(m) {
  const n = m.length;
  const a = m.map((row, i) => [...row, ...row.map((_, j) => (i === j ? 1 : 0))]);
  for (let i = 0; i < n; i++) {
    let p = i;
    for (let r = i + 1; r < n; r++) if (Math.abs(a[r][i]) > Math.abs(a[p][i])) p = r;
    [a[i], a[p]] = [a[p], a[i]];
    const d = a[i][i];
    for (let j = 0; j < 2 * n; j++) a[i][j] /= d;
    for (let r = 0; r < n; r++) {
      if (r === i) continue;
      const f = a[r][i];
      for (let j = 0; j < 2 * n; j++) a[r][j] -= f * a[i][j];
    }
  }
  return a.map((row) => row.slice(n));
}

// Two-sided 95 % Student t quantile (Cornish-Fisher expansion around the normal quantile)
function t95(df) {
  const z = 1.96;
  return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df * df);
}

// 95 % CI half-width of the fitted curve: delta method, s^2 * g' (J'J)^-1 g, with the
// residual variance s^2 of the fit and J the gradient at the observed concentrations
function ciHalfWidths(cpd, concs) {
  const df = Math.max(cpd.pts.length - 4, 1);
  const sse = cpd.pts.reduce((s, p) => s + Math.pow(p.r - fourPL(p.c, cpd.bot, cpd.top, cpd.ec50, cpd.hill), 2), 0);
  const jtj = [0, 1, 2, 3].map(() => [0, 0, 0, 0]);
  cpd.pts.forEach((p) => {
    const g = gradient(p.c, cpd);
    g.forEach((gi, i) => g.forEach((gj, j) => { jtj[i][j] += gi * gj; }));
  });
  jtj.forEach((row, i) => { row[i] += 1e-9; });
  const cov = invert(jtj);
  const k = t95(df) * Math.sqrt(sse / df);
  return concs.map((c) => {
    const g = gradient(c, cpd);
    const v = g.reduce((s, gi, i) => s + gi * g.reduce((u, gj, j) => u + cov[i][j] * gj, 0), 0);
    return k * Math.sqrt(Math.max(v, 0));
  });
}

// EC50 label: nM below 1000, μM above
function fmtEC50(ec50) {
  const nM = ec50 * 1e9;
  return nM < 1000 ? `EC₅₀ = ${Math.round(nM)} nM` : `EC₅₀ = ${+(nM / 1000).toFixed(2)} μM`;
}

const CURVE_C = Array.from({ length: 200 }, (_, i) => Math.pow(10, lo + ((hi - lo) * i) / 199));
series.forEach((cpd) => { cpd.hw = ciHalfWidths(cpd, CURVE_C); });

// Concentration for the tooltip: nM below 1000, μM above
function fmtConc(c) {
  const nM = c * 1e9;
  return nM < 1000 ? `${+nM.toPrecision(3)} nM` : `${+(nM / 1000).toPrecision(3)} μM`;
}

// Compounds hidden by a legend click: curve, points, band, reference lines and error bars go together
const hidden = new Set();

// Response range snapped outward to the 20 % tick step
const yLow = Math.floor((Math.min(...series.map((s) => s.bot), ...series.flatMap((s) => s.pts.map((p) => p.r - p.sem))) - 3) / 20) * 20;
const yHigh = Math.ceil((Math.max(...series.map((s) => s.top), ...series.flatMap((s) => s.pts.map((p) => p.r + p.sem))) + 3) / 20) * 20;

// Fitted curve (in legend) + observed scatter (hidden from legend) per compound
const datasets = series.flatMap((cpd, ci) => [
  {
    label: cpd.name,
    data: CURVE_C.map((c) => ({ x: c, y: fourPL(c, cpd.bot, cpd.top, cpd.ec50, cpd.hill) })),
    showLine: true,
    pointRadius: 0,
    borderColor: cpd.color,
    backgroundColor: "transparent",
    borderWidth: 3.5,
    tension: 0.3,
  },
  {
    label: `_pts${ci}`,
    data: cpd.pts.map((p) => ({ x: p.c, y: p.r, sem: p.sem })),
    showLine: false,
    pointRadius: 7,
    pointHoverRadius: 9,
    borderColor: t.pageBg,
    backgroundColor: cpd.color,
    borderWidth: 1.5,
  },
]);

// CI band plugin: drawn before the datasets so the bands sit behind the curves
const ciBandPlugin = {
  id: "ciBands",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea: A, scales: { x: xS, y: yS } } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(A.left, A.top, A.right - A.left, A.bottom - A.top);
    ctx.clip();

    series.forEach((cpd) => {
      if (hidden.has(cpd.name)) return;
      ctx.fillStyle = cpd.color + "33"; // 20% alpha fill
      ctx.beginPath();
      CURVE_C.forEach((c, i) => {
        const px = xS.getPixelForValue(c);
        const py = yS.getPixelForValue(fourPL(c, cpd.bot, cpd.top, cpd.ec50, cpd.hill) + cpd.hw[i]);
        i === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py);
      });
      for (let i = CURVE_C.length - 1; i >= 0; i--) {
        const c = CURVE_C[i];
        ctx.lineTo(
          xS.getPixelForValue(c),
          yS.getPixelForValue(fourPL(c, cpd.bot, cpd.top, cpd.ec50, cpd.hill) - cpd.hw[i])
        );
      }
      ctx.closePath();
      ctx.fill();
    });

    ctx.restore();
  },
};

// Overlay plugin: asymptotes, EC50 lines and SEM error bars
const overlayPlugin = {
  id: "overlay",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: A, scales: { x: xS, y: yS } } = chart;
    ctx.save();
    ctx.beginPath();
    ctx.rect(A.left, A.top, A.right - A.left, A.bottom - A.top);
    ctx.clip();

    // Top and bottom asymptote dashed lines
    series.forEach((cpd) => {
      if (hidden.has(cpd.name)) return;
      [cpd.bot, cpd.top].forEach((level) => {
        ctx.save();
        ctx.strokeStyle = cpd.color;
        ctx.lineWidth = 1.5;
        ctx.globalAlpha = 0.4;
        ctx.setLineDash([8, 6]);
        const yPx = yS.getPixelForValue(level);
        ctx.beginPath();
        ctx.moveTo(A.left, yPx);
        ctx.lineTo(A.right, yPx);
        ctx.stroke();
        ctx.restore();
      });
    });

    // EC50 dashed reference lines (vertical + horizontal) and text label
    series.forEach((cpd) => {
      if (hidden.has(cpd.name)) return;
      const mid = (cpd.bot + cpd.top) / 2;
      const xEC = xS.getPixelForValue(cpd.ec50);
      const yMid = yS.getPixelForValue(mid);
      const yBotPx = yS.getPixelForValue(cpd.bot);

      ctx.save();
      ctx.strokeStyle = cpd.color;
      ctx.lineWidth = 1.5;
      ctx.globalAlpha = 0.8;
      ctx.setLineDash([5, 4]);

      // Vertical: bottom asymptote to midpoint
      ctx.beginPath();
      ctx.moveTo(xEC, yBotPx);
      ctx.lineTo(xEC, yMid);
      ctx.stroke();

      // Horizontal: left axis to EC50
      ctx.beginPath();
      ctx.moveTo(A.left, yMid);
      ctx.lineTo(xEC, yMid);
      ctx.stroke();
      ctx.restore();

      // EC50 text label just below the vertical reference line
      ctx.save();
      ctx.fillStyle = cpd.color;
      ctx.globalAlpha = 0.9;
      ctx.font = "bold 14px sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillText(fmtEC50(cpd.ec50), xEC, yBotPx + 5);
      ctx.restore();
    });

    // SEM error bars on the observed points
    series.forEach((cpd, ci) => {
      const meta = chart.getDatasetMeta(ci * 2 + 1);
      if (!meta || hidden.has(cpd.name)) return;

      ctx.save();
      ctx.strokeStyle = cpd.color;
      ctx.lineWidth = 2;
      ctx.setLineDash([]);

      meta.data.forEach((el, i) => {
        const xPx = el.x;
        const { r, sem } = cpd.pts[i];
        const yT = yS.getPixelForValue(r + sem);
        const yB = yS.getPixelForValue(r - sem);
        const cap = 5;

        ctx.beginPath(); ctx.moveTo(xPx, yT); ctx.lineTo(xPx, yB); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(xPx - cap, yT); ctx.lineTo(xPx + cap, yT); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(xPx - cap, yB); ctx.lineTo(xPx + cap, yB); ctx.stroke();
      });

      ctx.restore();
    });

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "curve-dose-response · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 16 },
      },
      legend: {
        // A click on a compound hides its curve, points, band, reference lines and error bars
        onClick: (e, item, legend) => {
          if (item.compound === undefined) return;
          const chart = legend.chart;
          const off = !hidden.has(item.compound);
          off ? hidden.add(item.compound) : hidden.delete(item.compound);
          [item.datasetIndex, item.datasetIndex + 1].forEach((i) => chart.setDatasetVisibility(i, !off));
          chart.update();
        },
        labels: {
          usePointStyle: true,
          generateLabels: () => [
            ...series.map((cpd, i) => ({
              text: cpd.name,
              compound: cpd.name,
              strokeStyle: cpd.color,
              fillStyle: cpd.color,
              lineWidth: 3.5,
              fontColor: t.ink,
              pointStyle: "line",
              hidden: hidden.has(cpd.name),
              datasetIndex: i * 2,
            })),
            {
              text: "95% CI",
              strokeStyle: t.inkSoft,
              fillStyle: t.inkSoft + "55",
              lineWidth: 1,
              fontColor: t.ink,
              pointStyle: "rect",
              hidden: false,
            },
          ],
          font: { size: 16 },
          color: t.ink,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.label.startsWith("_pts"),
        callbacks: {
          title: () => "",
          label: (item) => {
            const cpd = series[Math.floor(item.datasetIndex / 2)];
            const { x, y, sem } = item.raw;
            return `${cpd.name}, ${fmtConc(x)}, ${y.toFixed(1)} % ± ${sem.toFixed(1)}`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: Math.pow(10, lo - 0.4),
        max: Math.pow(10, hi + 0.4),
        title: {
          display: true,
          text: CONCENTRATION,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => {
            const exp = Math.round(Math.log10(v));
            // superscript digits; "-" maps to the superscript minus
            return Math.abs(Math.log10(v) - exp) < 0.01
              ? "10" + String(exp).replace(/./g, (ch) => "⁰¹²³⁴⁵⁶⁷⁸⁹"[ch] ?? "⁻")
              : null;
          },
        },
        grid: { color: t.grid },
      },
      y: {
        min: yLow,
        max: yHigh,
        title: {
          display: true,
          text: RESPONSE,
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
          callback: (v) => `${v}%`,
        },
        grid: { color: (c) => (c.tick.value === yHigh ? "transparent" : t.grid) },
      },
    },
  },
  plugins: [ciBandPlugin, overlayPlugin],
});
