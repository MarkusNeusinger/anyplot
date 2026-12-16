// anyplot.ai
// curve-power-duration: Mean-Maximal Power Duration Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape

const tokens = window.ANYPLOT_TOKENS;

// Constants
const FIT_RANGE = [120, 1200];  // 2-20 min efforts, where the hyperbolic CP model holds
const REF_MARKS = [
  { t: 5, label: '5 s sprint' },
  { t: 60, label: '1 min' },
  { t: 300, label: '5 min' },
  { t: 1200, label: '20 min' },
];
const TICK_LABELS = {
  1: '1 s', 5: '5 s', 10: '10 s', 30: '30 s', 60: '1 min', 300: '5 min',
  600: '10 min', 1200: '20 min', 3600: '1 h', 7200: '2 h', 18000: '5 h',
};

// Columns: set these to your data's column names
const DURATION = 'Duration (s)';  // role: duration_s
const POWER = 'Mean-maximal power (W)';  // role: power_w
const MODEL_POWER = 'CP model power (W)';  // role: model_power_w

// Data: replace this block with your own records, one object per row
// Well-trained cyclist, monotonically non-increasing mean-maximal power
const KEY_PD = [
  [1, 1100], [2, 960], [5, 840], [10, 720],
  [20, 610], [30, 540], [45, 480], [60, 430],
  [90, 390], [120, 365], [180, 340], [240, 325],
  [300, 316], [420, 308], [600, 302], [900, 297],
  [1200, 294], [1800, 290], [2700, 287], [3600, 284],
  [5400, 282], [7200, 281], [10800, 279], [14400, 278], [18000, 276],
];
const data = Array.from({ length: 45 }, (_, i) => {
  const t = Math.pow(10, Math.log10(18000) * i / 44);
  const found = KEY_PD.findIndex(([t1]) => t1 >= t);
  const k = found < 0 ? KEY_PD.length - 1 : Math.max(1, found);
  const [t0, p0] = KEY_PD[k - 1];
  const [t1, p1] = KEY_PD[k];
  const alpha = (Math.log10(t) - Math.log10(t0)) / (Math.log10(t1) - Math.log10(t0));
  return { [DURATION]: t, [POWER]: p0 + (p1 - p0) * Math.min(1, alpha) };
});

// Plot: reads only data and the constants above
const durations = data.map((d) => d[DURATION]);
const powers = data.map((d) => d[POWER]);
const tMin = Math.min(...durations);
const tMax = Math.max(...durations);
const yMin = Math.floor(Math.min(...powers) * 0.9 / 100) * 100;
const yMax = Math.ceil(Math.max(...powers) * 1.05 / 100) * 100;

// Critical power model P(t) = CP + W'/t: least-squares line of power on 1/t over the fit range
const fitRows = data.filter((d) => d[DURATION] >= FIT_RANGE[0] && d[DURATION] <= FIT_RANGE[1]);
const invT = fitRows.map((d) => 1 / d[DURATION]);
const fitP = fitRows.map((d) => d[POWER]);
const meanX = invT.reduce((a, b) => a + b, 0) / invT.length;
const meanY = fitP.reduce((a, b) => a + b, 0) / fitP.length;
const WPRIME = invT.reduce((a, x, i) => a + (x - meanX) * (fitP[i] - meanY), 0)
  / invT.reduce((a, x) => a + (x - meanX) ** 2, 0);
const CP = meanY - WPRIME * meanX;

// The model is drawn from where it enters the visible power range
const modelStart = Math.max(tMin, WPRIME / (yMax - CP));
const modelData = Array.from({ length: 150 }, (_, i) => {
  const t = modelStart * Math.pow(tMax / modelStart, i / 149);
  return { x: t, y: CP + WPRIME / t };
});
const empiricalData = data.map((d) => ({ x: d[DURATION], y: d[POWER] }));

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// --- Annotation plugin: reference lines + CP asymptote ---------------------
const annotPlugin = {
  id: 'pdAnnotations',
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { left, right, top, bottom } = chart.chartArea;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;

    // Vertical dashed reference duration lines with rotated labels
    REF_MARKS.forEach(({ t: tVal, label }) => {
      const px = xScale.getPixelForValue(tVal);
      if (px < left || px > right) return;

      ctx.save();
      ctx.strokeStyle = tokens.inkSoft;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([5, 4]);
      ctx.globalAlpha = 0.45;
      ctx.beginPath();
      ctx.moveTo(px, top);
      ctx.lineTo(px, bottom);
      ctx.stroke();
      ctx.restore();

      // Rotated label drawn inside the chart area near the top
      ctx.save();
      ctx.translate(px - 8, top + 8);
      ctx.rotate(-Math.PI / 2);
      ctx.font = '13px "Inter", "Helvetica Neue", sans-serif';
      ctx.fillStyle = tokens.inkSoft;
      ctx.textAlign = 'right';
      ctx.textBaseline = 'middle';
      ctx.globalAlpha = 0.75;
      ctx.fillText(label, 0, 0);
      ctx.restore();
    });

    // Horizontal CP asymptote at 280 W
    const cpPy = yScale.getPixelForValue(CP);
    ctx.save();
    ctx.strokeStyle = tokens.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([8, 5]);
    ctx.globalAlpha = 0.4;
    ctx.beginPath();
    ctx.moveTo(left, cpPy);
    ctx.lineTo(right, cpPy);
    ctx.stroke();

    ctx.globalAlpha = 0.65;
    ctx.font = '13px "Inter", "Helvetica Neue", sans-serif';
    ctx.fillStyle = tokens.inkSoft;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'bottom';
    ctx.fillText(`CP = ${Math.round(CP)} W`, left + 6, cpPy - 3);
    ctx.restore();
  },
};

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: 'scatter',
  data: {
    datasets: [
      {
        label: `${POWER} (empirical)`,
        data: empiricalData,
        showLine: true,
        fill: false,
        borderColor: tokens.palette[0],
        backgroundColor: tokens.palette[0],
        borderWidth: 3,
        pointRadius: 3.5,
        pointHoverRadius: 6,
        pointBackgroundColor: tokens.palette[0],
        pointBorderColor: tokens.pageBg,
        pointBorderWidth: 1.5,
        cubicInterpolationMode: 'monotone',
        order: 2,
      },
      {
        label: `${MODEL_POWER}: CP + W′/t (W′ = ${(WPRIME / 1000).toFixed(1)} kJ)`,
        data: modelData,
        showLine: true,
        fill: false,
        borderColor: tokens.palette[1],
        backgroundColor: tokens.palette[1],
        borderWidth: 2,
        borderDash: [10, 6],
        pointRadius: 0,
        cubicInterpolationMode: 'monotone',
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 12, right: 40, bottom: 8, left: 8 },
    },
    plugins: {
      title: {
        display: true,
        text: 'curve-power-duration · javascript · chartjs · anyplot.ai',
        color: tokens.ink,
        font: { size: 22, weight: '500' },
        padding: { top: 4, bottom: 16 },
      },
      legend: {
        labels: {
          color: tokens.ink,
          font: { size: 14 },
          // the point outline is the page colour, so the line sample takes the series colour
          generateLabels(chart) {
            return Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => ({
              ...item,
              strokeStyle: chart.data.datasets[item.datasetIndex].borderColor,
              lineWidth: 3,
            }));
          },
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
          usePointStyle: true,
          pointStyle: 'line',
          boxWidth: 40,
          boxHeight: 10,
          padding: 16,
        },
      },
    },
    scales: {
      x: {
        type: 'logarithmic',
        min: tMin,
        max: tMax,
        title: {
          display: true,
          text: 'Duration',
          color: tokens.ink,
          font: { size: 15, weight: '500' },
          padding: { top: 8 },
        },
        afterBuildTicks(axis) {
          axis.ticks = Object.keys(TICK_LABELS).map(Number)
            .filter((v) => v >= tMin && v <= tMax).map((v) => ({ value: v }));
        },
        ticks: {
          color: tokens.inkSoft,
          font: { size: 13 },
          callback(value) {
            return TICK_LABELS[Math.round(value)] || null;
          },
        },
        border: { display: false },
        grid: { display: false },
      },
      y: {
        type: 'linear',
        min: yMin,
        max: yMax,
        title: {
          display: true,
          text: POWER,
          color: tokens.ink,
          font: { size: 15, weight: '500' },
          padding: { right: 8 },
        },
        ticks: {
          color: tokens.inkSoft,
          font: { size: 13 },
          stepSize: 100,
          callback(value) {
            return `${value} W`;
          },
        },
        border: { display: false },
        grid: { color: tokens.grid },
      },
    },
  },
  plugins: [annotPlugin],
});
