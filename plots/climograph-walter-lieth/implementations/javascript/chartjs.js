// anyplot.ai
// climograph-walter-lieth: Walter-Lieth Climate Diagram
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME || 'light';

// Columns: set these to your data's column names
const MONTH = "Month";  // role: month
const TEMPERATURE = "Temperature (°C)";  // role: temperature
const PRECIPITATION = "Precipitation (mm)";  // role: precipitation
const STATION = "Station";  // role: station_name
const ELEVATION = "Elevation (m a.s.l.)";  // role: elevation

// Data: Kızılırmak Basin, Turkey — continental Anatolia, 1991–2020 normals
const data = [
  { [MONTH]: "J", [TEMPERATURE]: -3, [PRECIPITATION]: 48, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "F", [TEMPERATURE]: -1, [PRECIPITATION]: 46, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "M", [TEMPERATURE]: 5, [PRECIPITATION]: 50, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "A", [TEMPERATURE]: 11, [PRECIPITATION]: 55, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "M", [TEMPERATURE]: 16, [PRECIPITATION]: 48, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "J", [TEMPERATURE]: 21, [PRECIPITATION]: 28, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "J", [TEMPERATURE]: 25, [PRECIPITATION]: 12, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "A", [TEMPERATURE]: 25, [PRECIPITATION]: 10, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "S", [TEMPERATURE]: 20, [PRECIPITATION]: 19, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "O", [TEMPERATURE]: 13, [PRECIPITATION]: 40, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "N", [TEMPERATURE]: 6, [PRECIPITATION]: 42, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
  { [MONTH]: "D", [TEMPERATURE]: 0, [PRECIPITATION]: 52, [STATION]: "Kızılırmak Basin, Turkey", [ELEVATION]: 1050 },
];

// Plot
const PERIOD = "1991–2020";
const months = data.map((d) => d[MONTH]);
const temperature = data.map((d) => d[TEMPERATURE]);
const precipitation = data.map((d) => d[PRECIPITATION]);

// Annual statistics for the header
const tempMean = (temperature.reduce((a, b) => a + b, 0) / temperature.length).toFixed(1);
const precipTotal = precipitation.reduce((a, b) => a + b, 0);

// Walter-Lieth axis bounds: precipitation scale = 2× temperature (10°C ↔ 20mm)
const TEMP_MIN = Math.min(0, Math.floor(Math.min(...temperature) / 10) * 10);
const TEMP_MAX = Math.max(Math.ceil(Math.max(...temperature) / 10), Math.ceil(Math.max(...precipitation) / 20)) * 10 + 10;
const PRCP_MIN = TEMP_MIN * 2, PRCP_MAX = TEMP_MAX * 2;

// Colors — semantic: temperature = red (#AE3030), precipitation = blue (#4467A3)
const TEMP_COL  = t.palette[4]; // #AE3030 matte red
const PRCP_COL  = t.palette[2]; // #4467A3 blue
const HUMID_CLR = 'rgba(68,103,163,0.28)';  // blue fill — humid period (precip > temp)
const ARID_CLR  = 'rgba(174,48,48,0.30)';   // red fill  — arid period (temp > precip)
const FROST_CLR = THEME === 'dark' ? 'rgba(240,239,232,0.85)' : 'rgba(26,26,23,0.80)';

// --- Helper: fill quadrilateral between two curve segments ------------------
function fillQuad(ctx, x0, ty0, py0, x1, ty1, py1, fill) {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(x0, ty0);
  ctx.lineTo(x1, ty1);
  ctx.lineTo(x1, py1);
  ctx.lineTo(x0, py0);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
  ctx.restore();
}

// --- Plugin: Walter-Lieth fills (humid / arid zones between the two curves) -
const wlFillPlugin = {
  id: 'wlFill',
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const d0 = chart.getDatasetMeta(0).data;  // temperature pixel points
    const d1 = chart.getDatasetMeta(1).data;  // precipitation pixel points
    if (!d0.length || !d1.length) return;

    for (let i = 0; i < d0.length - 1; i++) {
      const x0 = d0[i].x,    x1 = d0[i + 1].x;
      const ty0 = d0[i].y,   ty1 = d0[i + 1].y;
      const py0 = d1[i].y,   py1 = d1[i + 1].y;

      // Lower pixel-y = higher value; temp > precip means ty < py (arid)
      const arid0 = ty0 < py0;
      const arid1 = ty1 < py1;

      if (arid0 === arid1) {
        fillQuad(ctx, x0, ty0, py0, x1, ty1, py1, arid0 ? ARID_CLR : HUMID_CLR);
      } else {
        // Crossover — find intersection in pixel space
        // ty0 + f*(ty1-ty0) = py0 + f*(py1-py0)  →  f = (py0-ty0) / [(ty1-ty0)-(py1-py0)]
        const denom = (ty1 - ty0) - (py1 - py0);
        const f = Math.abs(denom) < 0.01 ? 0.5 : (py0 - ty0) / denom;
        const cx = x0 + f * (x1 - x0);
        const cy = ty0 + f * (ty1 - ty0);
        fillQuad(ctx, x0, ty0, py0, cx, cy,  cy,  arid0 ? ARID_CLR : HUMID_CLR);
        fillQuad(ctx, cx, cy,  cy,  x1, ty1, py1, arid1 ? ARID_CLR : HUMID_CLR);
      }
    }
  },
};

// --- Plugin: frost bands at chart bottom for months with mean T < 0°C ------
const frostPlugin = {
  id: 'frost',
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    const d0 = chart.getDatasetMeta(0).data;
    const n  = temperature.length;
    const bandH = Math.max(8, Math.round(chartArea.height * 0.025));

    for (let i = 0; i < n; i++) {
      if (temperature[i] < 0) {
        const cx = d0[i].x;
        const dx = i < n - 1 ? d0[i + 1].x - cx : cx - d0[i - 1].x;
        ctx.fillStyle = FROST_CLR;
        const x0 = Math.max(cx - dx * 0.45, chartArea.left);
        ctx.fillRect(x0, chartArea.bottom - bandH, cx + dx * 0.45 - x0, bandH);
      }
    }
  },
};

// --- Plugin: dashed 0°C reference line -------------------------------------
const zeroLinePlugin = {
  id: 'zeroLine',
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const zeroY = scales.yTemp.getPixelForValue(0);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(chartArea.left, zeroY);
    ctx.lineTo(chartArea.right, zeroY);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([5, 5]);
    ctx.stroke();
    ctx.restore();
  },
};

// --- Mount -----------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: 'line',
  plugins: [wlFillPlugin, frostPlugin, zeroLinePlugin],
  data: {
    labels: months,
    datasets: [
      {
        label: TEMPERATURE,
        data: temperature,
        yAxisID: 'yTemp',
        borderColor: TEMP_COL,
        backgroundColor: TEMP_COL,
        borderWidth: 3.5,
        pointRadius: 4,
        pointBackgroundColor: TEMP_COL,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        fill: false,
        tension: 0,
      },
      {
        label: PRECIPITATION,
        data: precipitation,
        yAxisID: 'yPrec',
        borderColor: PRCP_COL,
        backgroundColor: PRCP_COL,
        borderWidth: 3.5,
        pointRadius: 4,
        pointBackgroundColor: PRCP_COL,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        fill: false,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 30, bottom: 30, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: 'climograph-walter-lieth · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 22, weight: 'bold' },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: [
          data[0][STATION] + '  ·  ' + data[0][ELEVATION] + ' m a.s.l.  ·  ' + PERIOD,
          'Annual mean: ' + tempMean + ' °C   ·   Annual precipitation: ' + precipTotal + ' mm',
        ],
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 14 },
      },
      legend: {
        display: true,
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 20,
          padding: 16,
        },
      },
    },
    scales: {
      x: {
        ticks:  { color: t.inkSoft, font: { size: 14 } },
        grid:   { color: t.grid },
        border: { color: t.inkSoft },
      },
      yTemp: {
        type: 'linear',
        position: 'left',
        min: TEMP_MIN,
        max: TEMP_MAX,
        title: {
          display: true,
          text: TEMPERATURE,
          color: TEMP_COL,
          font: { size: 14, weight: 'bold' },
        },
        ticks: {
          color: TEMP_COL,
          font: { size: 13 },
          stepSize: 10,
        },
        grid:   { color: t.grid },
        border: { color: t.inkSoft },
      },
      yPrec: {
        type: 'linear',
        position: 'right',
        min: PRCP_MIN,
        max: PRCP_MAX,
        title: {
          display: true,
          text: PRECIPITATION,
          color: PRCP_COL,
          font: { size: 14, weight: 'bold' },
        },
        ticks: {
          color: PRCP_COL,
          font: { size: 13 },
          stepSize: 20,
          callback: (v) => v < 0 ? '' : v,
        },
        grid:   { drawOnChartArea: false },
        border: { color: t.inkSoft },
      },
    },
  },
});
