// anyplot.ai
// scatter-regression-polynomial: Scatter Plot with Polynomial Regression
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Small fixed-seed LCG: Math.random() is not reproducible in the browser.
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Least-squares polynomial fit (normal equations + Gaussian elimination).
// Returns [c0, c1, ..., cDegree] for y = c0 + c1*x + c2*x^2 + ...
function polyfit(xs, ys, degree) {
  const m = degree + 1;
  const xtx = Array.from({ length: m }, () => new Array(m).fill(0));
  const xty = new Array(m).fill(0);
  for (let i = 0; i < xs.length; i++) {
    const powers = new Array(2 * m - 1);
    let p = 1;
    for (let k = 0; k < powers.length; k++) {
      powers[k] = p;
      p *= xs[i];
    }
    for (let r = 0; r < m; r++) {
      xty[r] += powers[r] * ys[i];
      for (let c = 0; c < m; c++) xtx[r][c] += powers[r + c];
    }
  }
  for (let col = 0; col < m; col++) {
    let pivot = col;
    for (let r = col + 1; r < m; r++) {
      if (Math.abs(xtx[r][col]) > Math.abs(xtx[pivot][col])) pivot = r;
    }
    [xtx[col], xtx[pivot]] = [xtx[pivot], xtx[col]];
    [xty[col], xty[pivot]] = [xty[pivot], xty[col]];
    for (let r = col + 1; r < m; r++) {
      const factor = xtx[r][col] / xtx[col][col];
      for (let c = col; c < m; c++) xtx[r][c] -= factor * xtx[col][c];
      xty[r] -= factor * xty[col];
    }
  }
  const coeffs = new Array(m).fill(0);
  for (let r = m - 1; r >= 0; r--) {
    let sum = xty[r];
    for (let c = r + 1; c < m; c++) sum -= xtx[r][c] * coeffs[c];
    coeffs[r] = sum / xtx[r][r];
  }
  return coeffs;
}

// Columns: set these to your data's column names
const DOSE = "Fertilizer Applied (kg/hectare)"; // role: x
const YIELD = "Crop Yield (tons/hectare)"; // role: y

// Data: replace this block with your own records, one object per row
// Crop yield response to fertilizer dose: a textbook diminishing-returns
// curve that climbs steeply, flattens and tips over past the agronomic
// optimum, so a quadratic captures what a line cannot.
const rand = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
const data = Array.from({ length: 80 }, () => {
  const dose = 5 + rand() * 195;
  const trueYield = 2.1 + 0.085 * dose - 0.00021 * dose * dose;
  return { [DOSE]: dose, [YIELD]: Math.max(0, trueYield + gaussian() * 0.9) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DOSE] != null && d[YIELD] != null);
const xs = rows.map((d) => d[DOSE]);
const ys = rows.map((d) => d[YIELD]);
const n = rows.length;

const [c0, c1, c2] = polyfit(xs, ys, 2);
const predict = (x) => c0 + c1 * x + c2 * x * x;

const meanY = ys.reduce((a, b) => a + b, 0) / n;
const ssRes = ys.reduce((acc, y, i) => acc + (y - predict(xs[i])) ** 2, 0);
const ssTot = ys.reduce((acc, y) => acc + (y - meanY) ** 2, 0);
const rSquared = 1 - ssRes / ssTot;

const xMin = Math.min(...xs);
const xMax = Math.max(...xs);

// Approximate 90% prediction band: the OLS leverage formula (se widens away
// from the mean of x) applied to the quadratic's residual SE, with the "1 +"
// term for a new observation's own noise. Pinches near the data's center and
// widens at the ends.
const xBar = xs.reduce((a, b) => a + b, 0) / n;
const sxx = xs.reduce((acc, x) => acc + (x - xBar) ** 2, 0);
const df = n - 3; // three fitted parameters
const residualStdErr = Math.sqrt(ssRes / df);
const z90 = 1.645;
const tCrit90 = z90 + (z90 ** 3 + z90) / (4 * df); // Cornish-Fisher t quantile

const curvePoints = [];
const bandLower = [];
const bandWidth = [];
for (let i = 0; i <= 100; i++) {
  const x = xMin + ((xMax - xMin) * i) / 100;
  const y = predict(x);
  const half = tCrit90 * residualStdErr * Math.sqrt(1 + 1 / n + (x - xBar) ** 2 / sxx);
  curvePoints.push([x, y]);
  bandLower.push([x, y - half]);
  bandWidth.push([x, 2 * half]);
}

// Diminishing-returns onset: the dose past which the marginal yield gain has
// fallen to a quarter of its initial (low-dose) rate.
const initialSlope = c1 + 2 * c2 * xMin;
const plateauStart = Math.min(Math.max((0.25 * initialSlope - c1) / (2 * c2), xMin), xMax);

// Three significant digits for every coefficient, so the printed equation
// reproduces the drawn curve (x² coefficient is of order 1e-4).
const sig3 = (v) => Number(Math.abs(v).toPrecision(3)).toString();
const sign = (v) => (v >= 0 ? "+" : "−");
const equation = `y = ${c2 < 0 ? "−" : ""}${sig3(c2)}x² ${sign(c1)} ${sig3(c1)}x ${sign(c0)} ${sig3(c0)}`;
const fitSummary = `${equation}    |    R² = ${rSquared.toFixed(3)}`;

// Imprint "muted" semantic anchor (theme-adaptive); not part of ANYPLOT_TOKENS.
const muted = t.theme === "dark" ? "#A8A79F" : "#6B6A63";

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
    text: "scatter-regression-polynomial · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: fitSummary,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  xAxis: {
    title: { text: DOSE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: [
      {
        from: plateauStart,
        to: xMax,
        color: Highcharts.color(muted).setOpacity(0.1).get(),
        label: {
          text: "Diminishing returns",
          verticalAlign: "top",
          align: "center",
          y: 16,
          style: { color: t.inkSoft, fontSize: "12px", fontStyle: "italic" },
        },
      },
    ],
  },
  yAxis: {
    title: { text: YIELD, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    reversedStacks: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    area: { stacking: "normal", marker: { enabled: false }, enableMouseTracking: false },
  },
  series: [
    {
      type: "scatter",
      name: "Field Trials",
      data: rows.map((d) => [d[DOSE], d[YIELD]]),
      color: Highcharts.color(t.palette[0]).setOpacity(0.65).get(),
      zIndex: 5,
      marker: { radius: 5.5, lineWidth: 0.5, lineColor: t.pageBg },
      tooltip: {
        headerFormat: "",
        pointFormatter() {
          return `<b>Field Trials</b><br/>${DOSE}: ${this.x.toFixed(1)}<br/>${YIELD}: ${this.y.toFixed(2)}`;
        },
      },
    },
    {
      type: "spline",
      name: "Quadratic Fit",
      data: curvePoints,
      color: t.palette[1],
      lineWidth: 3,
      zIndex: 4,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    // Prediction band: a transparent area up to the lower bound, with an area
    // of the band's width stacked on top (arearange is not in the core bundle).
    {
      type: "area",
      name: "Band lower bound",
      data: bandLower,
      stack: "band",
      fillOpacity: 0,
      lineWidth: 0,
      zIndex: 1,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "area",
      name: "90% Prediction Band",
      data: bandWidth,
      stack: "band",
      color: muted,
      fillOpacity: 0.16,
      enableMouseTracking: false,
      lineWidth: 0,
      zIndex: 2,
    },
  ],
});
