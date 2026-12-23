// anyplot.ai
// density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 91/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const CUTOFF = 32; // specified compressive strength f′c (MPa): results below it fail acceptance
// standard normal CDF via the Abramowitz–Stegun 7.1.26 erf approximation (error < 1.5e-7)
const normalCdf = (z) => {
  const x = Math.abs(z) / Math.SQRT2;
  const k = 1 / (1 + 0.3275911 * x);
  const poly = k * (0.254829592 + k * (-0.284496736 + k * (1.421413741 + k * (-1.453152027 + k * 1.061405429))));
  const erf = 1 - poly * Math.exp(-x * x);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
};

// Columns: set these to your data's column names
const STRENGTH = "28-day compressive strength (MPa)"; // role: x
const DENSITY = "Probability density (1/MPa)"; // role: density

// Data: replace this block with your own records, one object per row
const data = (() => {
  const mean = 38; // mix designed for 38 MPa average cylinder strength
  const sd = 4; // plant's batch-to-batch standard deviation
  const n = 321;
  return Array.from({ length: n }, (_, i) => {
    const x = mean - 4 * sd + (8 * sd * i) / (n - 1);
    const density = Math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI));
    return { [STRENGTH]: Math.round(x * 1000) / 1000, [DENSITY]: density };
  });
})();

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[STRENGTH] != null && d[DENSITY] != null)
  .sort((a, b) => a[STRENGTH] - b[STRENGTH]);
const points = rows.map((d) => ({ x: d[STRENGTH], y: d[DENSITY] }));

// Mean and standard deviation of the drawn curve: the mean from its first moment, sigma
// from the peak height (a normal peak is 1 / (σ√2π)), which the ±4σ cut does not bias
let area = 0;
let m1 = 0;
for (let i = 1; i < points.length; i++) {
  const dx = points[i].x - points[i - 1].x;
  const [a, b] = [points[i - 1], points[i]];
  area += (dx * (a.y + b.y)) / 2;
  m1 += (dx * (a.x * a.y + b.x * b.y)) / 2;
}
const yMax = Math.max(...points.map((p) => p.y));
const mu = m1 / area;
const sigma = area / (yMax * Math.sqrt(2 * Math.PI));

// Density at the cut-off by linear interpolation, so the fill starts exactly there
const xMin = points[0].x;
const xMax = points[points.length - 1].x;
const cut = Math.min(Math.max(CUTOFF, xMin), xMax);
const right = Math.max(1, points.findIndex((p) => p.x >= cut));
const [p0, p1] = [points[right - 1], points[right]];
const yCut = p1.x === p0.x ? p1.y : p0.y + ((p1.y - p0.y) * (cut - p0.x)) / (p1.x - p0.x);
const tail = [...points.filter((p) => p.x < cut), { x: cut, y: yCut }];

// The shaded probability, from the normal CDF (includes the tail beyond the axis end)
const pTail = normalCdf((CUTOFF - mu) / sigma);

// x ticks at the standard deviation steps plus the cut-off
const sdTicks = Array.from({ length: 9 }, (_, i) => ({ value: mu + (i - 4) * sigma, k: i - 4 }));
const fmt = (v) => (Math.abs(v - Math.round(v)) < 0.05 ? v.toFixed(0) : v.toFixed(1));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Probability label beside the shaded tail, with a leader into the fill
const tailLabel = {
  id: "tailLabel",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xs = scales.x;
    const ys = scales.y;
    const anchorX = Math.max(cut - 0.6 * sigma, xMin);
    const ai = points.findIndex((p) => p.x >= anchorX);
    const ax = xs.getPixelForValue(anchorX);
    const ay = ys.getPixelForValue((points[Math.max(ai, 0)].y || yCut) * 0.4);
    const tx = xs.getPixelForValue(Math.max(cut - 1.4 * sigma, xMin));
    const ty = chartArea.top + 0.42 * (chartArea.bottom - chartArea.top);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(tx, ty + 14);
    ctx.lineTo(ax, ay);
    ctx.stroke();
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.font = "600 26px sans-serif";
    ctx.fillText(`P(X < ${fmt(CUTOFF)}) = ${pTail.toFixed(4)}`, tx, ty - 22);
    ctx.font = "18px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.fillText(`${(pTail * 100).toFixed(1)} % of cylinders below f′c`, tx, ty + 6);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: `Below specified strength f′c = ${fmt(CUTOFF)} MPa (lower tail)`,
        data: tail,
        borderColor: "transparent",
        backgroundColor: t.palette[0] + "8C",
        fill: "origin",
        pointRadius: 0,
        borderWidth: 0,
        order: 2,
      },
      {
        label: `Normal model, μ = ${mu.toFixed(1)} MPa, σ = ${sigma.toFixed(1)} MPa`,
        data: points,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 4,
        pointRadius: 0,
        fill: false,
        tension: 0,
        order: 1,
      },
      {
        label: "cut-off",
        data: [
          { x: cut, y: 0 },
          { x: cut, y: yMax * 0.55 },
        ],
        borderColor: t.ink,
        borderDash: [10, 6],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        order: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    layout: { padding: { left: 24, right: 40, top: 8, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "density-normal-shaded · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26, weight: "600" },
        padding: { top: 12, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Concrete cylinder acceptance tests: share of results expected below the specified strength",
        color: t.inkSoft,
        font: { size: 18 },
        padding: { bottom: 14 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 17 },
          usePointStyle: true,
          pointStyleWidth: 40,
          boxHeight: 16,
          padding: 20,
          filter: (item) => item.datasetIndex !== 2,
          generateLabels: (chart) =>
            chart.data.datasets.map((ds, i) => ({
              text: ds.label,
              pointStyle: i === 0 ? "rect" : "line",
              fillStyle: i === 0 ? ds.backgroundColor : ds.borderColor,
              strokeStyle: i === 0 ? ds.backgroundColor : ds.borderColor,
              lineWidth: i === 0 ? 0 : 4,
              fontColor: t.ink,
              datasetIndex: i,
              hidden: false,
            })),
        },
      },
      tooltip: { enabled: true },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        afterBuildTicks: (axis) => {
          const ticks = sdTicks.filter((s) => Math.abs(s.value - CUTOFF) > 0.25 * sigma).map((s) => ({ value: s.value }));
          if (CUTOFF >= xMin && CUTOFF <= xMax) ticks.push({ value: CUTOFF });
          axis.ticks = ticks.sort((a, b) => a.value - b.value);
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 16 },
          autoSkip: false,
          maxRotation: 0,
          callback: (v) => {
            if (Math.abs(v - CUTOFF) < 1e-9) return [fmt(v), "f′c"];
            const k = Math.round((v - mu) / sigma);
            return [fmt(v), k === 0 ? "μ" : `${k > 0 ? "+" : "−"}${Math.abs(k)}σ`];
          },
        },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: STRENGTH, color: t.ink, font: { size: 19 }, padding: { top: 10 } },
      },
      y: {
        min: 0,
        suggestedMax: yMax * 1.08,
        ticks: { color: t.inkSoft, font: { size: 16 }, callback: (v) => Number(v).toFixed(3) },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: DENSITY, color: t.ink, font: { size: 19 } },
      },
    },
  },
  plugins: [tailLabel],
});
