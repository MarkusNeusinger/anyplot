// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PLACE = "Place";  // role: category
const CAR = "By car";  // role: start_value
const TRAIN = "By train";  // role: end_value

// Data: travel times in minutes from an invented town to eleven invented places
const data = [
  { [PLACE]: "Brindlewick", [CAR]: 300, [TRAIN]: 230 },
  { [PLACE]: "Eskerford",   [CAR]: 165, [TRAIN]: 125 },
  { [PLACE]: "Harrowgate",  [CAR]: 240, [TRAIN]: 205 },
  { [PLACE]: "Oldmere",     [CAR]: 120, [TRAIN]: 95 },
  { [PLACE]: "Thornby",     [CAR]: 210, [TRAIN]: 195 },
  { [PLACE]: "Pellcombe",   [CAR]: 85,  [TRAIN]: 78 },
  { [PLACE]: "Dunlarrow",   [CAR]: 70,  [TRAIN]: 82 },
  { [PLACE]: "Wexmoor",     [CAR]: 35,  [TRAIN]: 55 },
  { [PLACE]: "Fennick",     [CAR]: 140, [TRAIN]: 175 },
  { [PLACE]: "Saltcombe",   [CAR]: 100, [TRAIN]: 145 },
  { [PLACE]: "Marrowdale",  [CAR]: 190, [TRAIN]: 250 },
];

// Plot: sort by train minus car so the places where the train wins come first (top)
const rows = [...data].sort((a, b) => (a[TRAIN] - a[CAR]) - (b[TRAIN] - b[CAR]));
const labels = rows.map((d) => d[PLACE]);
const carData = rows.map((d, i) => ({ x: d[CAR], y: i, row: d }));
const trainData = rows.map((d, i) => ({ x: d[TRAIN], y: i, row: d }));
const allValues = rows.flatMap((d) => [d[CAR], d[TRAIN]]);
const xMin = Math.max(0, Math.floor((Math.min(...allValues) - 30) / 25) * 25);
const xMax = Math.ceil((Math.max(...allValues) + 30) / 50) * 50;
const DOT_RADIUS = 11;

// Signed difference text with a true minus sign
const diffText = (d) => {
  const diff = d[TRAIN] - d[CAR];
  return (diff > 0 ? "+" : diff < 0 ? "−" : "") + Math.abs(diff) + " min";
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: fill full canvas with theme background
const bgPlugin = {
  id: "background",
  beforeDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
};

// Plugin: draw each connector from dot centre to dot centre, behind the dots
const dumbbellPlugin = {
  id: "dumbbell",
  beforeDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const meta0 = chart.getDatasetMeta(0);
    const meta1 = chart.getDatasetMeta(1);

    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2.5;
    ctx.globalAlpha = 0.55;
    ctx.lineCap = "butt";

    for (let i = 0; i < meta0.data.length; i++) {
      const p0 = meta0.data[i];
      const p1 = meta1.data[i];
      if (!p0 || !p1) continue;
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.lineTo(p1.x, p1.y);
      ctx.stroke();
    }
    ctx.restore();
  },
};

// Plugin: train-minus-car label beside each train dot, on the side away from the car dot
const diffLabelPlugin = {
  id: "diffLabels",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const carMeta = chart.getDatasetMeta(0);
    const trainMeta = chart.getDatasetMeta(1);

    ctx.save();
    ctx.font = `600 16px ${Chart.defaults.font.family}`;
    ctx.textBaseline = "middle";
    ctx.fillStyle = t.ink;

    trainMeta.data.forEach((p1, i) => {
      const p0 = carMeta.data[i];
      if (!p0 || !p1) return;
      const text = diffText(rows[i]);
      const toLeft = p1.x < p0.x;
      const w = ctx.measureText(text).width;
      const gap = DOT_RADIUS + 8;
      const x0 = toLeft ? p1.x - gap - w : p1.x + gap;
      // page-coloured plate keeps the grid lines out from behind the text
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(x0 - 4, p1.y - 12, w + 8, 24);
      ctx.fillStyle = t.ink;
      ctx.textAlign = "left";
      ctx.fillText(text, x0, p1.y);
    });
    ctx.restore();
  },
};

// Chart
const dotStyle = {
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: DOT_RADIUS,
  pointHoverRadius: DOT_RADIUS,
  pointHoverBorderWidth: 2,
  clip: false,
};

new Chart(canvas, {
  type: "scatter",
  plugins: [bgPlugin, dumbbellPlugin, diffLabelPlugin],
  data: {
    datasets: [
      { label: CAR, data: carData, backgroundColor: t.palette[0], hoverBackgroundColor: t.palette[0], ...dotStyle },
      { label: TRAIN, data: trainData, backgroundColor: t.palette[1], hoverBackgroundColor: t.palette[1], ...dotStyle },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "Car or Train from Quillhaven · dumbbell-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 16, bottom: 18 },
      },
      legend: {
        position: "top",
        // a legend click leaves both series visible
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 14,
          boxHeight: 14,
          padding: 20,
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        titleFont: { size: 16 },
        bodyFont: { size: 15 },
        displayColors: false,
        callbacks: {
          title: (items) => items[0].raw.row[PLACE],
          label: (item) => {
            const d = item.raw.row;
            return [`${CAR}: ${d[CAR]} min`, `${TRAIN}: ${d[TRAIN]} min`];
          },
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: "Travel time (minutes)",
          color: t.ink,
          font: { size: 16 },
          padding: { top: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        // the gridline on the right edge is hidden
        grid: { color: (ctx) => (ctx.tick.value === xMax ? "transparent" : t.grid) },
        border: { display: true, color: t.inkSoft, width: 1.5 },
        min: xMin,
        max: xMax,
      },
      y: {
        type: "linear",
        reverse: true,
        min: -0.5,
        max: rows.length - 0.5,
        // one tick per row, centred on its dots
        afterBuildTicks(axis) {
          axis.ticks = rows.map((_, i) => ({ value: i }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => labels[value] ?? "",
        },
        grid: { display: false },
        border: { display: true, color: t.inkSoft, width: 1.5 },
      },
    },
    layout: {
      padding: { left: 10, right: 24, top: 8, bottom: 12 },
    },
  },
});
