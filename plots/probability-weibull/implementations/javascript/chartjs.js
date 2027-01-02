// anyplot.ai
// probability-weibull: Weibull Probability Plot for Reliability Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants: Weibull probability ticks stay true for any data
const PROB_LEVELS = [0.01, 0.05, 0.10, 0.20, 0.30, 0.50, 0.6321, 0.80, 0.90, 0.95, 0.99];
const REF_PROB = 1 - Math.exp(-1); // 63.2 %: the cumulative probability reached at t = eta

// Columns: set these to your data's column names
const TIME = "Time to Failure (hours)";  // role: time_to_failure
const CENSORED = "Suspended";  // role: is_censored

// Data: replace this block with your own records, one object per row
const data = [
  [1580, false], [2100, false], [2540, true],
  [2870, false], [3200, false], [3450, true],
  [3720, false], [3980, false], [4150, false],
  [4380, false], [4600, true],  [4820, false],
  [5050, false], [5280, false], [5500, false],
  [5750, true],  [6020, false], [6340, false],
  [6700, false], [7100, false], [7550, true],
  [8200, false], [9100, false],
].map(([time, censored]) => ({ [TIME]: time, [CENSORED]: censored }));

// Plot: reads only data and the constants above
const sorted = data.filter((d) => d[TIME] != null && d[TIME] > 0).sort((a, b) => a[TIME] - b[TIME]);
const failures = sorted.filter((d) => !d[CENSORED]);
const suspensions = sorted.filter((d) => d[CENSORED]);
const nFail = failures.length;
const nUnits = sorted.length;

// Johnson's adjusted ranks (suspensions count as units still at risk), then Benard's
// median rank: rank = prev + (n + 1 - prev) / (1 + units from this one to the end),
// F = (rank - 0.3) / (n + 0.4)
let prevRank = 0;
const failureData = [];
sorted.forEach((d, i) => {
  if (d[CENSORED]) return;
  prevRank += (nUnits + 1 - prevRank) / (1 + (nUnits - i));
  const F = (prevRank - 0.3) / (nUnits + 0.4);
  failureData.push({ x: d[TIME], y: Math.log(-Math.log(1 - F)), F });
});

// OLS Weibull fit: ln(-ln(1-F)) = beta * ln(t) + c
const lnT = failureData.map(p => Math.log(p.x));
const yWei = failureData.map(p => p.y);
const m = lnT.length;
const xBar = lnT.reduce((s, v) => s + v, 0) / m;
const yBar = yWei.reduce((s, v) => s + v, 0) / m;
const ssxy = lnT.reduce((s, v, i) => s + (v - xBar) * (yWei[i] - yBar), 0);
const ssxx = lnT.reduce((s, v) => s + (v - xBar) ** 2, 0);
const betaHat = ssxy / ssxx;
const c0 = yBar - betaHat * xBar;
const etaHat = Math.exp(-c0 / betaHat);

// Suspension markers: project onto fitted line at their censoring times
const suspData = suspensions.map((d) => ({
  x: d[TIME],
  y: betaHat * Math.log(d[TIME]) + c0,
}));

// Axis ranges follow the data: a margin around the observed times and plotting positions
const allTimes = sorted.map((d) => d[TIME]);
const xLogMin = Math.log(Math.min(...allTimes) * 0.76);
const xLogMax = Math.log(Math.max(...allTimes) * 1.21);
const yMin = Math.min(...yWei) - 1.5;
const yMax = Math.max(...yWei) + 1.3;

// Fitted Weibull line across x range
const fitData = [];
for (let i = 0; i <= 60; i++) {
  const lnx = xLogMin + (i / 60) * (xLogMax - xLogMin);
  const y = betaHat * lnx + c0;
  if (y >= yMin && y <= yMax) fitData.push({ x: Math.exp(lnx), y });
}

// 63.2% reference line (y = 0 on Weibull scale, crossing at x = eta)
const refData = [
  { x: Math.exp(xLogMin), y: 0 },
  { x: Math.exp(xLogMax), y: 0 },
];

// Y-axis Weibull probability ticks
const yTickVals = PROB_LEVELS.map(p => Math.log(-Math.log(1 - p)));
const yTickLabels = PROB_LEVELS.map(p => (p === 0.6321 ? '63.2' : String(Math.round(p * 100))) + '%');

// L-shaped spine: draw only bottom + left borders, removing the default chart box
const spinePlugin = {
  id: 'spines',
  afterDatasetsDraw({ ctx, chartArea: { top, right, bottom, left } }) {
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(left, top);
    ctx.lineTo(left, bottom);
    ctx.moveTo(left, bottom);
    ctx.lineTo(right, bottom);
    ctx.stroke();
    ctx.restore();
  },
};

// Mount canvas
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Title — scale font size for long string (baseline: 22px at 67 chars)
const titleText = 'Turbine Blade Fatigue · probability-weibull · javascript · chartjs · anyplot.ai';
const titleSize = Math.max(14, Math.round(22 * 67 / titleText.length));

new Chart(canvas, {
  plugins: [spinePlugin],
  data: {
    datasets: [
      {
        type: 'line',
        label: `Weibull Fit  β = ${betaHat.toFixed(2)},  η = ${Math.round(etaHat).toLocaleString()} h`,
        data: fitData,
        borderColor: t.palette[2],
        borderWidth: 3,
        pointStyle: 'line',
        pointRadius: 0,
        fill: false,
        tension: 0,
        order: 3,
      },
      {
        type: 'line',
        label: `${(REF_PROB * 100).toFixed(1)}% Reference  (η = ${Math.round(etaHat).toLocaleString()} h)`,
        data: refData,
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [10, 6],
        pointStyle: 'line',
        pointRadius: 0,
        fill: false,
        order: 4,
      },
      {
        type: 'scatter',
        label: `Failures  (n = ${nFail})`,
        data: failureData,
        backgroundColor: t.palette[0],
        borderColor: t.palette[0],
        pointRadius: 7,
        pointHoverRadius: 9,
        order: 1,
      },
      {
        type: 'scatter',
        label: `Suspensions  (n = ${suspensions.length})`,
        data: suspData,
        backgroundColor: 'transparent',
        borderColor: t.palette[1],
        borderWidth: 2,
        pointStyle: 'crossRot',
        pointRadius: 7,
        pointHoverRadius: 9,
        order: 2,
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
        text: titleText,
        color: t.ink,
        font: { size: titleSize, weight: '500' },
        padding: { top: 8, bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 14,
          boxHeight: 14,
          padding: 14,
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => {
            if (ctx.datasetIndex === 2) {
              const p = failureData[ctx.dataIndex];
              return `t = ${p.x.toLocaleString()} h,  F = ${(p.F * 100).toFixed(1)}%`;
            }
            if (ctx.datasetIndex === 3) {
              return `Suspended at ${suspensions[ctx.dataIndex][TIME].toLocaleString()} h`;
            }
            return '';
          },
        },
      },
    },
    scales: {
      x: {
        type: 'logarithmic',
        min: Math.exp(xLogMin),
        max: Math.exp(xLogMax),
        title: {
          display: true,
          text: TIME,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (val) => {
            const lead = val / 10 ** Math.floor(Math.log10(val));
            return [1, 2, 3, 5, 7].some(k => Math.abs(lead - k) < 1e-9) ? val.toLocaleString() : '';
          },
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        type: 'linear',
        min: yMin,
        max: yMax,
        title: {
          display: true,
          text: 'Cumulative Failure Probability F(t)',
          color: t.ink,
          font: { size: 16 },
        },
        afterBuildTicks: (scale) => {
          scale.ticks = yTickVals.map(v => ({ value: v }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (val) => {
            const idx = yTickVals.findIndex(v => Math.abs(v - val) < 0.05);
            return idx >= 0 ? yTickLabels[idx] : '';
          },
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
