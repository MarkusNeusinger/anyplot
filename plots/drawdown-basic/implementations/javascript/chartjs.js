// anyplot.ai
// drawdown-basic: Drawdown Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const VALUE = "Portfolio Value"; // role: price

// Data: replace this block with your own records, one object per row
let seed = 42;
const nextUniform = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const nextGaussian = () => {
  const u1 = Math.max(nextUniform(), 1e-9);
  const u2 = nextUniform();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const tradingDays = [];
const cursor = new Date(Date.UTC(2024, 0, 2));
while (tradingDays.length < 504) {
  const weekday = cursor.getUTCDay();
  if (weekday !== 0 && weekday !== 6) tradingDays.push(cursor.toISOString().slice(0, 10));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}
let level = 100;
const data = tradingDays.map((day, i) => {
  if (i > 0) level *= 1 + 0.00035 + 0.011 * nextGaussian();
  return { [DAY]: day, [VALUE]: level };
});

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[DAY] != null && d[VALUE] != null);
const portfolioValue = valid.map((d) => d[VALUE]);
const n = valid.length;

const drawdown = [];
let peak = -Infinity;
for (let i = 0; i < n; i++) {
  peak = Math.max(peak, portfolioValue[i]);
  drawdown.push(((portfolioValue[i] - peak) / peak) * 100);
}

let troughIndex = 0;
for (let i = 1; i < n; i++) {
  if (drawdown[i] < drawdown[troughIndex]) troughIndex = i;
}
let peakIndex = troughIndex;
while (peakIndex > 0 && drawdown[peakIndex] < -1e-9) peakIndex--;
let recoveryIndex = -1;
for (let i = troughIndex + 1; i < n; i++) {
  if (drawdown[i] >= -1e-9) {
    recoveryIndex = i;
    break;
  }
}

const durationDays = troughIndex - peakIndex;
const recoveryText =
  recoveryIndex === -1
    ? "not yet recovered"
    : `recovered in ${recoveryIndex - troughIndex} trading days`;
const subtitleText = `Max drawdown ${drawdown[troughIndex].toFixed(1)}% · ${durationDays} trading days to trough · ${recoveryText}`;

const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const labels = valid.map((d) => {
  const day = new Date(d[DAY]);
  return `${monthNames[day.getUTCMonth()]} ${day.getUTCFullYear()}`;
});
// X labels: first trading day of every second month (Jan, Mar, May, ...), computed from the dates
const firstMonth = new Date(valid[0][DAY]);
const monthIndex = (d) => d.getUTCFullYear() * 12 + d.getUTCMonth();
const labelRows = new Set();
valid.forEach((d, i) => {
  const day = new Date(d[DAY]);
  const isFirstOfMonth = i === 0 || monthIndex(new Date(valid[i - 1][DAY])) !== monthIndex(day);
  if (isFirstOfMonth && (monthIndex(day) - monthIndex(firstMonth)) % 2 === 0) labelRows.add(i);
});

// Solid ink line at 0 %, drawn above the fill so it stays visible in both themes
const zeroLine = {
  id: "zeroLine",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const y0 = scales.y.getPixelForValue(0);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(chartArea.left, y0);
    ctx.lineTo(chartArea.right, y0);
    ctx.lineWidth = 2;
    ctx.strokeStyle = t.ink;
    ctx.stroke();
    ctx.restore();
  },
};

const maxDrawdownPoint = drawdown.map((v, i) => (i === troughIndex ? v : null));
// Recoveries: first day back at zero after an episode that fell deeper than 4%
const recoveryPoint = drawdown.map(() => null);
let episodeLow = 0;
for (let i = 0; i < n; i++) {
  if (drawdown[i] < -1e-9) {
    episodeLow = Math.min(episodeLow, drawdown[i]);
  } else {
    if (episodeLow < -4) recoveryPoint[i] = drawdown[i];
    episodeLow = 0;
  }
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  plugins: [zeroLine],
  data: {
    labels,
    datasets: [
      {
        label: VALUE,
        data: portfolioValue,
        borderColor: t.inkSoft,
        backgroundColor: "transparent",
        borderWidth: 1.5,
        pointRadius: 0,
        tension: 0,
        fill: false,
        pointStyle: "line",
        yAxisID: "y1",
        order: 0,
      },
      {
        label: "Drawdown",
        data: drawdown,
        borderColor: t.palette[4],
        backgroundColor: `${t.palette[4]}33`,
        borderWidth: 2.5,
        pointRadius: 0,
        tension: 0,
        fill: "origin",
        pointStyle: "rect",
        yAxisID: "y",
        order: 1,
      },
      {
        label: "Max Drawdown",
        data: maxDrawdownPoint,
        borderColor: "transparent",
        backgroundColor: t.amber,
        pointRadius: 8,
        pointBorderColor: t.ink,
        pointBorderWidth: 1.5,
        pointStyle: "rectRot",
        showLine: false,
        clip: false,
        yAxisID: "y",
        order: 2,
      },
      {
        label: "Recovery",
        data: recoveryPoint,
        borderColor: "transparent",
        backgroundColor: t.palette[0],
        pointRadius: 8,
        pointBorderColor: t.ink,
        pointBorderWidth: 1.5,
        pointStyle: "circle",
        showLine: false,
        clip: false,
        yAxisID: "y",
        order: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "drawdown-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 38, weight: "500" },
        padding: { bottom: 10 },
      },
      subtitle: {
        display: true,
        text: subtitleText,
        color: t.inkSoft,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 21 }, usePointStyle: true, boxWidth: 24, padding: 32 },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 20 },
          autoSkip: false,
          maxRotation: 0,
          minRotation: 0,
          callback: (value, index) => (labelRows.has(index) ? labels[index] : ""),
        },
        grid: { display: false },
        title: { display: true, text: DAY, color: t.ink, font: { size: 22 } },
      },
      y: {
        position: "left",
        max: 0,
        ticks: {
          color: t.inkSoft,
          font: { size: 20 },
          callback: (value) => `${value}%`,
        },
        grid: { color: t.grid },
        title: { display: true, text: "Drawdown (%)", color: t.ink, font: { size: 22 } },
      },
      y1: {
        position: "right",
        ticks: { color: t.inkSoft, font: { size: 20 } },
        grid: { display: false },
        title: { display: true, text: VALUE, color: t.ink, font: { size: 22 } },
      },
    },
  },
});
