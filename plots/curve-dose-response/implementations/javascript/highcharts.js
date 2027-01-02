// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPOUND = "Compound"; // role: compound
const CONCENTRATION = "Concentration (M)"; // role: concentration
const RESPONSE = "Response (%)"; // role: response
const SEM = "SEM (%)"; // role: response_sem

// Data: replace this block with your own records, one object per row
const data = [
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-9, [RESPONSE]: 2.93, [SEM]: 4.62 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 3e-9, [RESPONSE]: 6.76, [SEM]: 4.57 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-8, [RESPONSE]: 3.1, [SEM]: 3.28 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 3e-8, [RESPONSE]: 18.47, [SEM]: 3.41 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-7, [RESPONSE]: 51.62, [SEM]: 5.33 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 3e-7, [RESPONSE]: 82.31, [SEM]: 3.19 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-6, [RESPONSE]: 97.57, [SEM]: 2.72 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 3e-6, [RESPONSE]: 86.11, [SEM]: 4.22 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-5, [RESPONSE]: 95.97, [SEM]: 3.02 },
  { [COMPOUND]: "AX-217", [CONCENTRATION]: 1e-4, [RESPONSE]: 97.51, [SEM]: 3.01 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-9, [RESPONSE]: 5.34, [SEM]: 3.16 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 3e-9, [RESPONSE]: 9.2, [SEM]: 3.71 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-8, [RESPONSE]: 6.95, [SEM]: 5.06 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 3e-8, [RESPONSE]: 9.49, [SEM]: 2.91 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-7, [RESPONSE]: 26, [SEM]: 3.52 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 3e-7, [RESPONSE]: 43.32, [SEM]: 4.08 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-6, [RESPONSE]: 53.6, [SEM]: 3.38 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 3e-6, [RESPONSE]: 69.33, [SEM]: 3.06 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-5, [RESPONSE]: 84.08, [SEM]: 4.59 },
  { [COMPOUND]: "AX-309", [CONCENTRATION]: 1e-4, [RESPONSE]: 79.91, [SEM]: 2.6 },
];

// Plot: reads only data and the constants above

// 4-parameter logistic in log10 concentration; p = [bottom, top, log10 EC50, Hill slope]
const fourPL = (x, p) => p[0] + (p[1] - p[0]) / (1 + Math.pow(10, p[3] * (p[2] - x)));

// Gradient of the model with respect to p
const gradient = (x, p) => {
  const u = Math.pow(10, p[3] * (p[2] - x));
  const s = 1 / (1 + u);
  const k = -(p[1] - p[0]) * s * s * u * Math.LN10;
  return [1 - s, s, k * p[3], k * (p[2] - x)];
};

// Inverse of a small square matrix by Gauss-Jordan elimination with partial pivoting
const invert = (m) => {
  const n = m.length;
  const a = m.map((row, i) => [...row, ...row.map((_, j) => (i === j ? 1 : 0))]);
  for (let c = 0; c < n; c++) {
    const piv = a.reduce((best, _, r) => (r >= c && Math.abs(a[r][c]) > Math.abs(a[best][c]) ? r : best), c);
    [a[c], a[piv]] = [a[piv], a[c]];
    const d = a[c][c];
    a[c] = a[c].map((v) => v / d);
    a.forEach((row, r) => {
      if (r !== c) {
        const f = row[c];
        a[r] = row.map((v, j) => v - f * a[c][j]);
      }
    });
  }
  return a.map((row) => row.slice(n));
};

// Sum of squared residuals of the model at parameters q
const sse = (xs, ys, q) => xs.reduce((sum, x, i) => sum + (ys[i] - fourPL(x, q)) ** 2, 0);

// Normal equations (JtJ and Jtr) of the least-squares problem at parameters q
const normalEquations = (xs, ys, q) => {
  const J = xs.map((x) => gradient(x, q));
  const JtJ = q.map((_, i) => q.map((__, j) => J.reduce((sum, g) => sum + g[i] * g[j], 0)));
  const Jtr = q.map((_, i) => J.reduce((sum, g, k) => sum + g[i] * (ys[k] - fourPL(xs[k], q)), 0));
  return { JtJ, Jtr };
};

// Least-squares 4PL fit by Levenberg-Marquardt; returns the parameters and their covariance
const fitLeastSquares = (xs, ys) => {
  const sorted = [...xs].sort((a, b) => a - b);
  let p = [Math.min(...ys), Math.max(...ys), sorted[Math.floor(xs.length / 2)], 1];
  let lambda = 1e-3;
  for (let iter = 0; iter < 500; iter++) {
    const { JtJ, Jtr } = normalEquations(xs, ys, p);
    const damped = JtJ.map((row, i) => row.map((v, j) => (i === j ? v * (1 + lambda) : v)));
    const inv = invert(damped);
    const trial = p.map((v, i) => v + inv[i].reduce((sum, w, j) => sum + w * Jtr[j], 0));
    if (sse(xs, ys, trial) < sse(xs, ys, p)) {
      p = trial;
      lambda = Math.max(lambda / 3, 1e-12);
    } else {
      lambda *= 4;
    }
  }
  const dof = xs.length - p.length;
  const cov = invert(normalEquations(xs, ys, p).JtJ).map((row) => row.map((v) => (v * sse(xs, ys, p)) / dof));
  return { p, cov, dof };
};

// Two-sided 95% Student-t quantile by degrees of freedom
const T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228];
const tCrit = (dof) => (dof <= 10 ? T975[dof - 1] : 1.96 + 2.4 / dof);

// Concentration in M as a readable nM / µM / mM string
const CONC_UNITS = [["mM", 1e-3], ["µM", 1e-6], ["nM", 1e-9], ["pM", 1e-12]];
const formatConc = (c) => {
  const [name, size] = CONC_UNITS.find(([, s]) => c >= s * 0.999) ?? CONC_UNITS[CONC_UNITS.length - 1];
  return +(c / size).toPrecision(2) + " " + name;
};

const compounds = [...new Set(data.map((d) => d[COMPOUND]))];
// Only rows with a usable concentration and response are fitted and drawn
const usable = data.filter((d) => d[CONCENTRATION] > 0 && Number.isFinite(d[RESPONSE]));
const rowsOf = (name) => usable.filter((d) => d[COMPOUND] === name);
const fits = compounds.map((name) => {
  const rows = rowsOf(name);
  const fit = fitLeastSquares(rows.map((d) => Math.log10(d[CONCENTRATION])), rows.map((d) => d[RESPONSE]));
  return { name, rows, ...fit, bottom: fit.p[0], top: fit.p[1], ec50: Math.pow(10, fit.p[2]) };
});

// Fitted curves: 201 log-spaced points across the measured concentration range
const concs = usable.map((d) => d[CONCENTRATION]);
const logMin = Math.log10(Math.min(...concs));
const logMax = Math.log10(Math.max(...concs));
const xs = Array.from({ length: 201 }, (_, i) => logMin + ((logMax - logMin) * i) / 200);
const curves = fits.map((f) => xs.map((x) => [Math.pow(10, x), fourPL(x, f.p)]));

// 95% confidence band of the fitted curve (delta method), first compound:
// a transparent base area plus a stacked band of the interval width
const halfWidth = (f, x) => {
  const g = gradient(x, f.p);
  const variance = g.reduce((sum, gi, i) => sum + gi * g.reduce((s, gj, j) => s + gj * f.cov[i][j], 0), 0);
  return tCrit(f.dof) * Math.sqrt(variance);
};
const halves = xs.map((x) => halfWidth(fits[0], x));
const ciLower = curves[0].map(([c, y], i) => [c, y - halves[i]]);
const ciWidth = curves[0].map(([c], i) => [c, 2 * halves[i]]);

// SEM error bars with caps as one null-separated line per compound (a cap is 0.015 decades wide)
const CAP = Math.pow(10, 0.015);
const errorBars = (rows) =>
  rows.filter((d) => Number.isFinite(d[SEM])).flatMap((d) => {
    const c = d[CONCENTRATION];
    const lo = d[RESPONSE] - d[SEM];
    const hi = d[RESPONSE] + d[SEM];
    return [[c, lo], [c, hi], null, [c / CAP, hi], [c * CAP, hi], null, [c / CAP, lo], [c * CAP, lo], null];
  });

const yTop = Math.max(...fits.map((f) => f.top));
const yMin = -yTop * 0.05;
const yMax = yTop * 1.12;
const xLo = Math.min(...concs);
const xHi = Math.max(...concs);

// Reference lines are series linked to their fit, so the legend hides them with the compound
const refLine = (f, i, extra) => ({
  type: "line",
  linkedTo: "fit" + i,
  color: t.palette[i],
  marker: { enabled: false },
  enableMouseTracking: false,
  ...extra,
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90,
    marginRight: 210,
    marginBottom: 90,
    marginLeft: 80,
  },
  credits: { enabled: false },
  colors: t.palette,

  title: {
    text: "curve-dose-response · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Lines: least-squares 4PL fits  |  Shaded band: 95% CI of the fit for " + compounds[0] + "  |  Dashed lines: EC₅₀ and asymptotes",
    style: { color: t.inkSoft, fontSize: "14px" },
  },

  xAxis: {
    type: "logarithmic",
    title: { text: CONCENTRATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    min: xLo / 1.25,
    max: xHi * 1.25,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      useHTML: true,
      formatter: function () {
        return "10<sup>" + Math.round(Math.log10(this.value)) + "</sup>";
      },
    },
  },

  yAxis: {
    title: { text: RESPONSE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}%" },
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 10,
    reversedStacks: false,
  },

  legend: {
    enabled: true,
    align: "right",
    verticalAlign: "middle",
    layout: "vertical",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderWidth: 1,
    borderRadius: 4,
    padding: 12,
    symbolWidth: 24,
  },

  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter: function () {
      return this.series.options.custom.compound + ", " + formatConc(this.x) + ", response " + this.y.toFixed(1) + " %";
    },
  },

  plotOptions: {
    series: { animation: false, cropThreshold: Infinity },
    spline: { lineWidth: 3, marker: { enabled: false } },
    area: { stacking: "normal", lineWidth: 0, marker: { enabled: false }, enableMouseTracking: false },
  },

  series: fits.flatMap((f, i) => {
    const vertical = refLine(f, i, {
      name: f.name + " EC₅₀",
      dashStyle: "ShortDash",
      lineWidth: 1.5,
      zIndex: 5,
      data: [
        [f.ec50, yMin],
        {
          x: f.ec50,
          y: yMax,
          dataLabels: {
            enabled: true,
            format: "EC₅₀ " + String(f.name).split(" ").pop(),
            align: i === 0 ? "right" : "left",
            x: i === 0 ? -6 : 6,
            y: 26,
            allowOverlap: true,
            crop: false,
            overflow: "allow",
            style: { color: t.palette[i], fontSize: "13px", fontWeight: "600", textOutline: "none" },
          },
        },
      ],
    });
    const band =
      i === 0
        ? [
            // Transparent base up to the lower bound, then the band of interval width on top of it
            { type: "area", linkedTo: "fit0", name: f.name + " lower bound", data: ciLower, color: "transparent", fillColor: "transparent", zIndex: 1 },
            { type: "area", linkedTo: "fit0", name: f.name + " 95% CI", data: ciWidth, color: t.palette[0], fillColor: "rgba(0,158,115,0.18)", zIndex: 1 },
          ]
        : [];
    return [
      {
        type: "spline",
        id: "fit" + i,
        name: f.name + " (fit)",
        data: curves[i],
        color: t.palette[i],
        zIndex: 5,
        custom: { compound: f.name },
      },
      ...band,
      {
        type: "scatter",
        name: f.name + " (data)",
        data: f.rows.map((d) => ({ x: d[CONCENTRATION], y: d[RESPONSE] })),
        color: t.palette[i],
        marker: { radius: 6, symbol: i % 2 === 0 ? "circle" : "square", lineWidth: 1.5, lineColor: t.pageBg },
        zIndex: 8,
        linkedTo: "fit" + i,
        custom: { compound: f.name },
      },
      refLine(f, i, { name: f.name + " SEM", data: errorBars(f.rows), lineWidth: 2, zIndex: 7 }),
      vertical,
      // EC50 half-maximal response, meeting the vertical EC50 line on the curve
      refLine(f, i, { name: f.name + " half response", dashStyle: "ShortDash", lineWidth: 1.5, zIndex: 5, data: [[xLo, (f.bottom + f.top) / 2], [xHi, (f.bottom + f.top) / 2]] }),
      // Top and bottom asymptotes of this compound's fit
      refLine(f, i, { name: f.name + " top", dashStyle: "LongDash", lineWidth: 1, zIndex: 4, data: [[xLo, f.top], [xHi, f.top]] }),
      refLine(f, i, { name: f.name + " bottom", dashStyle: "LongDash", lineWidth: 1, zIndex: 4, data: [[xLo, f.bottom], [xHi, f.bottom]] }),
    ];
  }),
});
