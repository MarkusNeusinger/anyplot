// anyplot.ai
// bubble-basic: Basic Bubble Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
const t = window.ANYPLOT_TOKENS;

// Constants
const R_MAX = 42; // radius in px of the bubble with the largest size value
const RATING_SCALE = [1, 10]; // the rating scale itself, not the sample's range

// Columns: set these to your data's column names
const PRICE = "Price ($)"; // role: x
const QUALITY = "Quality Rating (1–10)"; // role: y
const SALES = "Monthly sales (units)"; // role: size

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const data = Array.from({ length: 70 }, () => {
  const price = 15 + rand() * 205; // $15 - $220
  const noise = (rand() - 0.5) * 2.4; // +-1.2 keeps ratings inside 1-10 without a clamp
  const quality = 2.5 + (price / 220) * 4 + noise;
  const sales = 10 + rand() * 90; // 10-100 units sold per month
  return { [PRICE]: price, [QUALITY]: quality, [SALES]: sales };
});

// Plot: reads only data and the constants above
const sizeMax = Math.max(...data.map((d) => d[SALES]).filter((v) => v != null));
const sizeMin = Math.min(...data.map((d) => d[SALES]).filter((v) => v != null));

// Area proportional to the size value: a value twice as large has twice the area
const bubbleRadius = (size) => R_MAX * Math.sqrt(size / sizeMax);

const hexToRgba = (hex, alpha) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
};

// One style for data marks and legend reference bubbles alike
const FILL_ALPHA = 0.55;
const OUTLINE_WIDTH = 1.5;
const fillColor = hexToRgba(t.palette[0], FILL_ALPHA);
const outlineColor = hexToRgba(t.ink, 0.65);

// Largest first, so smaller bubbles draw on top of larger ones
const ordered = [...data].sort((a, b) => b[SALES] - a[SALES]);
const bubbleData = ordered.map((d) => ({
  x: d[PRICE],
  y: d[QUALITY],
  r: bubbleRadius(d[SALES]),
}));

// Size legend: a card of reference bubbles drawn like the data marks
const legendValues = [sizeMin, (sizeMin + sizeMax) / 2, sizeMax];
const sizeLegend = {
  id: "sizeLegend",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    // Offset clear of the y-axis tick-label gutter
    const left = chartArea.left + 56;
    const cx = left + R_MAX + 24;
    const spacing = 2 * R_MAX + 20;
    const panelX = left - 16;
    const panelY = chartArea.top - 4;
    const panelW = 2 * (R_MAX + 12) + 90;
    const panelH = 54 + 2 * R_MAX + (legendValues.length - 1) * spacing;
    ctx.save();
    ctx.fillStyle = t.elevatedBg;
    ctx.beginPath();
    ctx.roundRect(panelX, panelY, panelW, panelH, 10);
    ctx.fill();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.font = "bold 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.fillText(SALES, left, chartArea.top + 16);
    legendValues.forEach((val, i) => {
      const cy = chartArea.top + 36 + R_MAX + i * spacing;
      ctx.beginPath();
      ctx.arc(cx, cy, bubbleRadius(val), 0, Math.PI * 2);
      ctx.fillStyle = fillColor;
      ctx.fill();
      ctx.lineWidth = OUTLINE_WIDTH;
      ctx.strokeStyle = outlineColor;
      ctx.stroke();
      ctx.font = "16px sans-serif";
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(`${Math.round(val)}`, cx + R_MAX + 12, cy + 5);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bubble",
  data: {
    datasets: [
      {
        label: "Products",
        data: bubbleData,
        backgroundColor: fillColor,
        borderColor: outlineColor,
        borderWidth: OUTLINE_WIDTH,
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
        text: "bubble-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx) => {
            const d = ordered[ctx.dataIndex];
            return `Price $${d[PRICE].toFixed(0)} · Quality ${d[QUALITY].toFixed(1)} · Sales ${Math.round(d[SALES])} units`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (val) => `$${val}`,
        },
        grid: { color: t.grid },
        title: { display: true, text: PRICE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: RATING_SCALE[0],
        max: RATING_SCALE[1],
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: QUALITY, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [sizeLegend],
});
