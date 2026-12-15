// anyplot.ai
// curve-power-duration: Mean-Maximal Power Duration Curve
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-13

//# anyplot-orientation: landscape

const tokens = window.ANYPLOT_TOKENS;

// Constants: reference durations and human-readable ticks of a power-duration curve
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
const DURATION = 'Duration';  // role: duration_s
const POWER = 'Power (W)';  // role: power_w
const MODEL_POWER = 'CP model: P(t) = CP + W′/t';  // role: model_power_w

// Data: replace this block with your own records, one object per row
// Well-trained cyclist (CP ≈ 280 W, W′ ≈ 20 000 J); empirical power never rises with duration
const CP = 280;         // Critical power (W)
const W_PRIME = 20000;  // Anaerobic work capacity (J)
const KEY_PD = [
  [1, 1100], [2, 960], [5, 840], [10, 720],
  [20, 610], [30, 540], [45, 480], [60, 430],
  [90, 390], [120, 365], [180, 340], [240, 325],
  [300, 316], [420, 308], [600, 302], [900, 297],
  [1200, 294], [1800, 290], [2700, 287], [3600, 284],
  [5400, 282], [7200, 281], [10800, 279], [14400, 278], [18000, 276],
];

// Log-space linear interpolation between the key points
function empPower(t) {
  for (let i = 0; i < KEY_PD.length - 1; i++) {
    const [t0, p0] = KEY_PD[i];
    const [t1, p1] = KEY_PD[i + 1];
    if (t >= t0 && t <= t1) {
      const a = (Math.log10(t) - Math.log10(t0)) / (Math.log10(t1) - Math.log10(t0));
      return p0 + (p1 - p0) * a;
    }
  }
  return KEY_PD[KEY_PD.length - 1][1];
}

// 45 log-spaced durations from 1 s to 5 h; the model is kept where it stays below the sprint peak
const N_POINTS = 45;
const T_MIN = KEY_PD[0][0];
const T_MAX = KEY_PD[KEY_PD.length - 1][0];
const data = Array.from({ length: N_POINTS }, (_, i) => {
  const t = Math.pow(10, Math.log10(T_MIN) + (Math.log10(T_MAX) - Math.log10(T_MIN)) * i / (N_POINTS - 1));
  const model = CP + W_PRIME / t;
  return { [DURATION]: t, [POWER]: empPower(t), [MODEL_POWER]: model <= KEY_PD[0][1] ? model : null };
});

// Plot: reads only data and the constants above
const durations = data.map((d) => d[DURATION]);
const powers = data.map((d) => d[POWER]);
const xMin = Math.min(...durations);
const xMax = Math.max(...durations);
const yMin = Math.floor((Math.min(...powers) * 0.8) / 100) * 100;
const yMax = Math.ceil((Math.max(...powers) * 1.07) / 100) * 100;

// Critical power = intercept of model power against 1/t (least squares over the model rows)
const fitRows = data.filter((d) => d[MODEL_POWER] != null);
const mx = fitRows.reduce((s, d) => s + 1 / d[DURATION], 0) / fitRows.length;
const my = fitRows.reduce((s, d) => s + d[MODEL_POWER], 0) / fitRows.length;
const slope = fitRows.reduce((s, d) => s + (1 / d[DURATION] - mx) * (d[MODEL_POWER] - my), 0)
  / fitRows.reduce((s, d) => s + (1 / d[DURATION] - mx) ** 2, 0);
const cpFit = Math.round(my - slope * mx);

const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Annotation plugin: reference lines + CP asymptote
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
      ctx.font = '15px "Inter", "Helvetica Neue", sans-serif';
      ctx.translate(px - 4, top + 8 + ctx.measureText(label).width);
      ctx.rotate(-Math.PI / 2);
      ctx.fillStyle = tokens.inkSoft;
      ctx.textAlign = 'left';
      ctx.textBaseline = 'bottom';
      ctx.globalAlpha = 0.9;
      ctx.fillText(label, 0, 0);
      ctx.restore();
    });

    // Horizontal CP asymptote
    const cpPy = yScale.getPixelForValue(cpFit);
    ctx.save();
    ctx.strokeStyle = tokens.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([8, 5]);
    ctx.globalAlpha = 0.4;
    ctx.beginPath();
    ctx.moveTo(left, cpPy);
    ctx.lineTo(right, cpPy);
    ctx.stroke();

    ctx.globalAlpha = 0.9;
    ctx.font = '15px "Inter", "Helvetica Neue", sans-serif';
    ctx.fillStyle = tokens.inkSoft;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'bottom';
    ctx.fillText(`CP = ${cpFit} W`, left + 6, cpPy - 3);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: 'scatter',
  data: {
    datasets: [
      {
        label: 'Mean-maximal power (empirical)',
        data: data.map((d) => ({ x: d[DURATION], y: d[POWER] })),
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
      },
      {
        label: MODEL_POWER,
        data: fitRows.map((d) => ({ x: d[DURATION], y: d[MODEL_POWER] })),
        showLine: true,
        fill: false,
        borderColor: tokens.palette[1],
        backgroundColor: tokens.palette[1],
        borderWidth: 2.5,
        borderDash: [10, 6],
        pointRadius: 0,
        cubicInterpolationMode: 'monotone',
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
          boxWidth: 28,
          padding: 16,
        },
      },
    },
    scales: {
      x: {
        type: 'logarithmic',
        min: xMin,
        max: xMax,
        title: {
          display: true,
          text: DURATION,
          color: tokens.ink,
          font: { size: 15, weight: '500' },
          padding: { top: 8 },
        },
        afterBuildTicks(axis) {
          axis.ticks = Object.keys(TICK_LABELS)
            .map(Number)
            .filter((v) => v >= xMin && v <= xMax)
            .map((v) => ({ value: v }));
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
