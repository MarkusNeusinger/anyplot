// anyplot.ai
// scatter-regression-linear: Scatter Plot with Linear Regression
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AD_SPEND = "Monthly Ad Spend ($1,000s)"; // role: x
const REVENUE = "Monthly Sales Revenue ($1,000s)"; // role: y

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const randNormal = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
const data = Array.from({ length: 70 }, () => {
  const x = 5 + rand() * 45; // $5k-$50k monthly ad spend
  return { [AD_SPEND]: x, [REVENUE]: 1.8 * x + 18 + randNormal() * 14 };
});

// Plot: reads only data and the constants above
const n = data.length;
const xs = data.map((d) => d[AD_SPEND]);
const ys = data.map((d) => d[REVENUE]);
const xMean = xs.reduce((a, b) => a + b, 0) / n;
const yMean = ys.reduce((a, b) => a + b, 0) / n;
const sXX = xs.reduce((a, x) => a + (x - xMean) ** 2, 0);
const sXY = xs.reduce((a, x, i) => a + (x - xMean) * (ys[i] - yMean), 0);
const slope = sXY / sXX;
const intercept = yMean - slope * xMean;
const ssRes = xs.reduce((a, x, i) => a + (ys[i] - (slope * x + intercept)) ** 2, 0);
const ssTot = ys.reduce((a, y) => a + (y - yMean) ** 2, 0);
const rSquared = 1 - ssRes / ssTot;
const seEstimate = Math.sqrt(ssRes / (n - 2));
const tCritical = 1.96 + 2.4 / (n - 2); // t(0.975, df) approximation for the 95% CI

const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const steps = 40;
const regressionPoints = [];
const ciUpperPoints = [];
const ciLowerPoints = [];
for (let i = 0; i <= steps; i++) {
  const x0 = xMin + ((xMax - xMin) * i) / steps;
  const yHat = slope * x0 + intercept;
  const margin = tCritical * seEstimate * Math.sqrt(1 / n + (x0 - xMean) ** 2 / sXX);
  regressionPoints.push({ x: x0, y: yHat });
  ciUpperPoints.push({ x: x0, y: yHat + margin });
  ciLowerPoints.push({ x: x0, y: yHat - margin });
}
const scatterPoints = data.map((d) => ({ x: d[AD_SPEND], y: d[REVENUE] }));

// Colors (Imprint palette)
const withAlpha = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;
const pointColor = withAlpha(t.palette[0], 0.65);
const lineColor = t.palette[1];
const mutedInk = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // muted anchor (confidence-band fill)
const bandColor = withAlpha(mutedInk, 0.18);

// Regression-equation callout: box placed on the first spot (anchor on the fit, side) that leaves every point uncovered
const equationText = `y = ${slope.toFixed(2)}x + ${intercept.toFixed(1)}`;
const calloutPlugin = {
  id: "regressionCallout",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;
    const boxW = 200;
    const boxH = 42;
    const gap = 26;
    const markers = scatterPoints.map((p) => [xScale.getPixelForValue(p.x), yScale.getPixelForValue(p.y)]);
    const hits = (bx, by) =>
      markers.some(([mx, my]) => mx > bx - 10 && mx < bx + boxW + 10 && my > by - 10 && my < by + boxH + 10);

    let best = null;
    for (const frac of [0.62, 0.5, 0.72, 0.4, 0.82, 0.3]) {
      const anchor = regressionPoints[Math.round(steps * frac)];
      const px = xScale.getPixelForValue(anchor.x);
      const py = yScale.getPixelForValue(anchor.y);
      for (const [dx, dy] of [[1, -1], [-1, 1], [1, 1], [-1, -1]]) {
        const bx = dx > 0 ? px + gap : px - boxW - gap;
        const by = dy < 0 ? py - boxH - gap : py + gap;
        const inside = bx > chartArea.left && bx + boxW < chartArea.right && by > chartArea.top && by + boxH < chartArea.bottom;
        if (inside && !hits(bx, by)) {
          best = { px, py, bx, by, dx, dy };
          break;
        }
      }
      if (best) break;
    }
    if (!best) return;
    const { px, py, bx, by, dx, dy } = best;
    const anchorX = dx > 0 ? bx : bx + boxW;
    const anchorY = dy < 0 ? by + boxH : by;

    ctx.save();
    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(px, py);
    ctx.lineTo(anchorX, anchorY);
    ctx.stroke();

    ctx.fillStyle = lineColor;
    ctx.beginPath();
    ctx.arc(px, py, 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 6);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = t.ink;
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(equationText, bx + boxW / 2, by + boxH / 2);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  plugins: [calloutPlugin],
  data: {
    datasets: [
      {
        label: "",
        type: "line",
        data: ciUpperPoints,
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: "95% Confidence Interval",
        type: "line",
        data: ciLowerPoints,
        borderWidth: 0,
        pointRadius: 0,
        fill: "-1",
        backgroundColor: bandColor,
        tension: 0,
      },
      {
        label: "Linear regression",
        type: "line",
        data: regressionPoints,
        borderColor: lineColor,
        borderWidth: 3.5,
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: "Observations",
        data: scatterPoints,
        backgroundColor: pointColor,
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 7,
        pointHoverRadius: 7,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "scatter-regression-linear · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: [`R² = ${rSquared.toFixed(3)}`],
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.text !== "",
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: AD_SPEND, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
