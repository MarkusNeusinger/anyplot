// anyplot.ai
// qq-basic: Basic Q-Q Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Inverse standard normal CDF (Acklam's rational approximation).
function invNorm(p) {
  const a = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2,
             1.383577518672690e2, -3.066479806614716e1, 2.506628277459239e0];
  const b = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2,
             6.680131188771972e1, -1.328068155288572e1];
  const c = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838e0,
             -2.549732539343734e0, 4.374664141464968e0, 2.938163982698783e0];
  const d = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996e0,
             3.754408661907416e0];
  const pLow = 0.02425;
  const pHigh = 1 - pLow;
  if (p < pLow) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
           ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p <= pHigh) {
    const q = p - 0.5;
    const r = q * q;
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q /
           (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  }
  const q = Math.sqrt(-2 * Math.log(1 - p));
  return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
          ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
}

// Columns: set these to your data's column names
const LOAD_TIME = "Page load time (s)";  // role: sample

// Data: replace this block with your own records, one object per row.
// Right-skewed (lognormal) page-load times, a classic case where a normality
// assumption needs checking before applying parametric tests.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const rows = [];
  for (let i = 0; i < 150; i++) {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    rows.push({ [LOAD_TIME]: Math.exp(-0.35 + 0.45 * z) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const sample = data.map((d) => d[LOAD_TIME]).filter((v) => v != null).sort((a, b) => a - b);
const n = sample.length;
const mean = sample.reduce((s, v) => s + v, 0) / n;
const std = Math.sqrt(sample.reduce((s, v) => s + (v - mean) ** 2, 0) / (n - 1));

// Standardized sample quantiles vs. theoretical normal quantiles: under a
// perfect normal fit the points fall on the y = x diagonal.
const points = sample.map((value, i) => [invNorm((i + 0.5) / n), (value - mean) / std]);

const allValues = points.flat();
const lo = Math.min(...allValues);
const hi = Math.max(...allValues);
const pad = (hi - lo) * 0.08;
const axisMin = lo - pad;
const axisMax = hi + pad;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "qq-basic · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Page load times vs. normal distribution",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: { title: { text: "Theoretical Quantiles (z-score)",
                     style: { color: t.inkSoft, fontSize: "16px" } },
           min: axisMin, max: axisMax,
           lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
           gridLineWidth: 1,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  yAxis: { title: { text: "Sample Quantiles (z-score)",
                     style: { color: t.inkSoft, fontSize: "16px" } },
           min: axisMin, max: axisMax,
           lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineColor: t.grid,
           labels: { style: { color: t.inkSoft, fontSize: "14px" } } },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px" },
            itemHoverStyle: { color: t.ink } },
  plotOptions: { series: { animation: false } },
  tooltip: {
    headerFormat: "",
    pointFormatter() {
      return `<b>${this.series.name}</b><br/>` +
        `Theoretical quantile (z-score): ${Highcharts.numberFormat(this.x, 2)}<br/>` +
        `Sample quantile (z-score): ${Highcharts.numberFormat(this.y, 2)}`;
    },
  },
  series: [
    {
      name: "Reference (y = x)",
      type: "line",
      data: [[axisMin, axisMin], [axisMax, axisMax]],
      color: t.ink,
      dashStyle: "Dash",
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
    {
      name: "Sample",
      type: "scatter",
      data: points,
      color: t.palette[0],
      marker: { radius: 4.5, symbol: "circle", lineWidth: 0 },
    },
  ],
});
