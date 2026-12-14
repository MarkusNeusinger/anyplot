// anyplot.ai
// acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Reproducible RNG: LCG seed=42 + Box-Muller transform
function makeLCG(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(1664525, s) + 1013904223) >>> 0; return s / 4294967296; };
}
function makeNormal(lcg) {
  return () => {
    const u1 = lcg() + 1e-10, u2 = lcg();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
}

// ACF: sample autocorrelation for lags 0..maxLag
function computeACF(x, maxLag) {
  const n = x.length;
  const mu = x.reduce((a, b) => a + b, 0) / n;
  const v  = x.reduce((s, xi) => s + (xi - mu) ** 2, 0) / n;
  const r = [1.0];
  for (let h = 1; h <= maxLag; h++) {
    let c = 0;
    for (let i = 0; i < n - h; i++) c += (x[i] - mu) * (x[i + h] - mu);
    r.push(c / (n * v));
  }
  return r;
}

// PACF: Durbin–Levinson recursion, returns values for lags 1..maxLag
function computePACF(rho, maxLag) {
  const p = [];
  let phi = [rho[1]];
  p.push(rho[1]);
  for (let k = 2; k <= maxLag; k++) {
    let num = rho[k], den = 1;
    for (let j = 0; j < k - 1; j++) {
      num -= phi[j] * rho[k - 1 - j];
      den -= phi[j] * rho[j + 1];
    }
    const phikk = num / den;
    p.push(phikk);
    const np = new Array(k);
    np[k - 1] = phikk;
    for (let j = 0; j < k - 1; j++) np[j] = phi[j] - phikk * phi[k - 2 - j];
    phi = np;
  }
  return p;
}

// Columns: set these to your data's column names
const TIME = "Day";  // role: timestamp
const VALUE = "Temperature anomaly (°C)";  // role: value

// Data: daily temperature anomalies at a weather station, an AR(2) series
// X_t = 0.7 X_{t-1} - 0.2 X_{t-2} + eps_t, N = 300
const randn = makeNormal(makeLCG(42));
const series = new Array(300).fill(0);
for (let i = 2; i < series.length; i++) {
  series[i] = 0.7 * series[i - 1] - 0.2 * series[i - 2] + randn();
}
const data = series.map((v, i) => ({ [TIME]: i, [VALUE]: v }));

// Plot: reads only data and the constants above
const x = data.map((d) => d[VALUE]);
const N = x.length;
const MAX_LAG = Math.min(35, Math.floor(N / 4));
const acfVals  = computeACF(x, MAX_LAG);           // lags 0..MAX_LAG
const pacfVals = computePACF(acfVals, MAX_LAG);    // lags 1..MAX_LAG
const ci = 1.96 / Math.sqrt(N);                    // 95% confidence bound

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 72,
    marginBottom: 75,
    marginLeft: 78,
    marginRight: 50
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "acf-pacf · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
  },
  subtitle: {
    text: `Daily ${VALUE.toLowerCase()} at a weather station · N = ${N} days · dashed lines show 95% confidence bounds`,
    style: { color: t.inkSoft, fontSize: "14px" }
  },
  xAxis: {
    min: 0,
    max: MAX_LAG,
    tickInterval: 5,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: "Lag", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } }
  },
  yAxis: [
    {
      top: "0%",
      height: "46%",
      max: Math.max(...acfVals) * 1.15,
      title: { text: "ACF", style: { color: t.inkSoft, fontSize: "16px" } },
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        format: "{value:.2f}"
      },
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      plotLines: [
        { value: 0, color: t.inkSoft, width: 1, zIndex: 2 },
        {
          value: ci,
          color: t.amber,
          dashStyle: "ShortDash",
          width: 1.5,
          zIndex: 3,
          label: {
            text: "95% CI",
            align: "right",
            x: -6,
            style: { color: t.amber, fontSize: "14px" }
          }
        },
        { value: -ci, color: t.amber, dashStyle: "ShortDash", width: 1.5, zIndex: 3 }
      ]
    },
    {
      top: "54%",
      height: "46%",
      offset: 0,
      title: { text: "PACF", style: { color: t.inkSoft, fontSize: "16px" } },
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        format: "{value:.2f}"
      },
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      plotLines: [
        { value: 0, color: t.inkSoft, width: 1, zIndex: 2 },
        { value:  ci, color: t.amber, dashStyle: "ShortDash", width: 1.5, zIndex: 3 },
        { value: -ci, color: t.amber, dashStyle: "ShortDash", width: 1.5, zIndex: 3 }
      ]
    }
  ],
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    column: { pointWidth: 2, borderWidth: 0, grouping: false, threshold: 0 },
    scatter: { showInLegend: false }
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  series: [
    {
      name: "ACF",
      type: "column",
      data: acfVals.map((v, i) => ({ x: i, y: v })),
      yAxis: 0,
      color: t.palette[0]
    },
    {
      name: "ACF dots",
      type: "scatter",
      data: acfVals.map((v, i) => ({ x: i, y: v })),
      yAxis: 0,
      color: t.palette[0],
      marker: { radius: 4, symbol: "circle" }
    },
    {
      name: "PACF",
      type: "column",
      data: pacfVals.map((v, i) => ({ x: i + 1, y: v })),
      yAxis: 1,
      color: t.palette[1]
    },
    {
      name: "PACF dots",
      type: "scatter",
      data: pacfVals.map((v, i) => ({ x: i + 1, y: v })),
      yAxis: 1,
      color: t.palette[1],
      marker: { radius: 4, symbol: "circle" }
    }
  ]
});
