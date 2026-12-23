// anyplot.ai
// density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: a detector channel's Gaussian preamplifier noise and its trigger thresholds
const MEAN = 0; // noise voltage mean (µV)
const SD = 2.2; // noise voltage standard deviation (µV)
const CUT_LOW = -5.0; // lower trigger threshold (µV)
const CUT_HIGH = 5.0; // upper trigger threshold (µV)

// Standard normal CDF via the Abramowitz–Stegun erf approximation (error < 1.5e-7)
const normCdf = (z) => {
  const s = Math.abs(z) / Math.SQRT2;
  const k = 1 / (1 + 0.3275911 * s);
  const poly = k * (0.254829592 + k * (-0.284496736 + k * (1.421413741 + k * (-1.453152027 + k * 1.061405429))));
  const erf = 1 - poly * Math.exp(-s * s);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
};

// Columns: set these to your data's column names
const VOLTAGE = "Noise voltage (µV)"; // role: x
const DENSITY = "Probability density (1/µV)"; // role: density

// Data: replace this block with your own records, one object per row
const data = (() => {
  const n = 400;
  const lo = MEAN - 4 * SD;
  const hi = MEAN + 4 * SD;
  const xs = Array.from({ length: n }, (_, i) => lo + ((hi - lo) * i) / (n - 1));
  xs.push(CUT_LOW, CUT_HIGH);
  xs.sort((a, b) => a - b);
  return xs.map((x) => ({
    [VOLTAGE]: x,
    [DENSITY]: Math.exp(-0.5 * ((x - MEAN) / SD) ** 2) / (SD * Math.sqrt(2 * Math.PI)),
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VOLTAGE] != null).sort((a, b) => a[VOLTAGE] - b[VOLTAGE]);
const curve = rows.map((d) => [d[VOLTAGE], d[DENSITY]]);
const xMin = rows[0][VOLTAGE];
const xMax = rows[rows.length - 1][VOLTAGE];
const pLow = normCdf((CUT_LOW - MEAN) / SD);
const pHigh = 1 - normCdf((CUT_HIGH - MEAN) / SD);
const pct = (p) => `${(100 * p).toFixed(2)}%`;
const fmt = (v) => (v < 0 ? `−${Math.abs(v).toFixed(1)}` : v.toFixed(1));

// Each tail: its rows beyond the cut-off, the cut-off row carrying the probability label
const tail = (keep, cut, p, side, align) => {
  const pts = rows.filter((d) => d[DENSITY] != null && keep(d[VOLTAGE])).map((d) => [d[VOLTAGE], d[DENSITY]]);
  const anchor = pts.reduce((best, pt) => (Math.abs(pt[0] - cut) < Math.abs(best[0] - cut) ? pt : best), pts[0]);
  return pts.map((pt) =>
    pt === anchor
      ? {
          x: pt[0],
          y: pt[1],
          dataLabels: {
            enabled: true,
            useHTML: false,
            align,
            x: align === "right" ? -14 : 14,
            y: -46,
            format: `${side} tail: ${pct(p)}`,
            style: { color: t.ink, fontSize: "17px", fontWeight: "600", textOutline: "none" },
          },
        }
      : pt
  );
};

// Ticks at whole standard deviations when the axis spans a readable number of them
const sigmaSpan = (xMax - xMin) / SD;
const sigmaTicks = [];
if (sigmaSpan <= 12) {
  for (let k = Math.ceil((xMin - MEAN) / SD - 1e-9); MEAN + k * SD <= xMax + 1e-9; k++) sigmaTicks.push(MEAN + k * SD);
}

const thresholdLine = (value) => ({
  value,
  color: t.ink,
  width: 1.5,
  dashStyle: "Dash",
  zIndex: 4,
  label: {
    text: `threshold ${fmt(value)} µV`,
    rotation: 0,
    align: value < MEAN ? "right" : "left",
    x: value < MEAN ? -8 : 8,
    y: 22,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 36, 20, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Detector Noise False Triggers · density-normal-shaded · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
  },
  subtitle: {
    text: `Gaussian noise, mean ${fmt(MEAN)} µV, σ = ${SD.toFixed(1)} µV · both tails together: ${pct(pLow + pHigh)} of noise samples cross a threshold`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: {
    min: xMin,
    max: xMax,
    tickPositions: sigmaTicks.length ? sigmaTicks : undefined,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: {
      useHTML: false,
      formatter() {
        if (!sigmaTicks.length) return fmt(this.value);
        const k = Math.round((this.value - MEAN) / SD);
        const sig = k === 0 ? "μ" : `${k > 0 ? "+" : "−"}${Math.abs(k)}σ`;
        return `${fmt(this.value)}<br>${sig}`;
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    title: { text: VOLTAGE, style: { color: t.inkSoft, fontSize: "16px" } },
    plotLines: [thresholdLine(CUT_LOW), thresholdLine(CUT_HIGH)],
  },
  yAxis: {
    min: 0,
    title: { text: DENSITY, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    layout: "horizontal",
    itemDistance: 40,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { valueDecimals: 4, headerFormat: "", pointFormat: "{point.x:.2f} µV: {point.y:.4f}" },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, states: { inactive: { opacity: 1 } } },
    area: { threshold: 0, lineWidth: 0, fillOpacity: 0.55, enableMouseTracking: false },
  },
  series: [
    {
      type: "area",
      id: "tails",
      name: `False-trigger region, |V| beyond threshold (${pct(pLow + pHigh)} in both tails)`,
      color: t.palette[0],
      data: tail((x) => x <= CUT_LOW, CUT_LOW, pLow, "Lower", "right"),
      zIndex: 1,
    },
    {
      type: "area",
      linkedTo: "tails",
      name: "Upper tail",
      color: t.palette[0],
      data: tail((x) => x >= CUT_HIGH, CUT_HIGH, pHigh, "Upper", "left"),
      zIndex: 1,
    },
    {
      type: "line",
      name: `Normal density, μ = ${fmt(MEAN)} µV, σ = ${SD.toFixed(1)} µV`,
      color: t.palette[0],
      lineWidth: 3,
      data: curve,
      zIndex: 3,
    },
  ],
});
