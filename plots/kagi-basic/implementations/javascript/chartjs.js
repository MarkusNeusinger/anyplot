// anyplot.ai
// kagi-basic: Basic Kagi Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const YANG = t.palette[0]; // #009E73 brand green — up/gain (semantic exception)
const YIN = t.palette[4]; // #AE3030 matte red — down/loss (semantic exception)

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const CLOSE = "Close price ($)"; // role: close

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}
const rand = lcg(42);
let price = 128;
const data = Array.from({ length: 300 }, (_, i) => {
  if (i > 0) price = Math.max(20, price + 0.05 + (rand() - 0.5) * 5);
  return { [DAY]: new Date(Date.UTC(2024, 0, 1 + i)).toISOString().slice(0, 10), [CLOSE]: price };
});

// Plot: reads only data and the constants above
const closes = data.filter((d) => d[CLOSE] != null).map((d) => d[CLOSE]);
const nDays = closes.length;

// --- Kagi construction: zigzag pivots at the reversal threshold ------------
const reversalPct = 0.04;
let direction = null; // null | "up" | "down"
let extreme = closes[0];
let extremeIdx = 0;
const pivots = [];

for (let i = 1; i < closes.length; i++) {
  const price = closes[i];
  if (direction === null) {
    if (price - extreme >= extreme * reversalPct) {
      pivots.push({ idx: extremeIdx, price: extreme });
      direction = "up";
      extreme = price;
      extremeIdx = i;
    } else if (extreme - price >= extreme * reversalPct) {
      pivots.push({ idx: extremeIdx, price: extreme });
      direction = "down";
      extreme = price;
      extremeIdx = i;
    } else if (price > extreme) {
      extreme = price;
      extremeIdx = i;
    }
  } else if (direction === "up") {
    if (price > extreme) {
      extreme = price;
      extremeIdx = i;
    } else if (extreme - price >= extreme * reversalPct) {
      pivots.push({ idx: extremeIdx, price: extreme });
      direction = "down";
      extreme = price;
      extremeIdx = i;
    }
  } else {
    if (price < extreme) {
      extreme = price;
      extremeIdx = i;
    } else if (price - extreme >= extreme * reversalPct) {
      pivots.push({ idx: extremeIdx, price: extreme });
      direction = "up";
      extreme = price;
      extremeIdx = i;
    }
  }
}
pivots.push({ idx: extremeIdx, price: extreme });

// Yang/yin: a column thickens on breaking the prior same-type pivot (shoulder
// for up columns, waist for down columns) and thins on the opposite break.
// The first column has no prior pivot to compare against, so it starts thick
// (yang) by convention — harmless here since the series' first move is up.
let thick = true;
const columns = [];
for (let k = 0; k < pivots.length - 1; k++) {
  const from = pivots[k];
  const to = pivots[k + 1];
  const up = to.price > from.price;
  const prevSamePivot = k - 1 >= 0 ? pivots[k - 1] : null;
  if (prevSamePivot) {
    if (up && to.price > prevSamePivot.price) thick = true;
    if (!up && to.price < prevSamePivot.price) thick = false;
  }
  columns.push({ up, thick });
}

// Explicit vertical (price move) + horizontal (column shift) points, since a
// Kagi chart's x-axis is the line index, not time.
const kagiPoints = [{ x: 0, y: pivots[0].price }];
for (let k = 0; k < columns.length; k++) {
  const col = columns[k];
  kagiPoints.push({ x: k, y: pivots[k + 1].price, thick: col.thick });
  if (k < columns.length - 1) {
    kagiPoints.push({ x: k + 1, y: pivots[k + 1].price, thick: col.thick });
  }
}

// --- Mount -------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Price",
        data: kagiPoints,
        borderColor: YANG,
        pointRadius: 0,
        tension: 0,
        segment: {
          borderColor: (ctx) => (kagiPoints[ctx.p1DataIndex].thick ? YANG : YIN),
          borderWidth: (ctx) => (kagiPoints[ctx.p1DataIndex].thick ? 7 : 2.5),
        },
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
        text: "kagi-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: `${reversalPct * 100}% reversal threshold · ${nDays} daily closes`,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          boxPadding: 6,
          padding: 14,
          generateLabels: () => [
            { text: "Yang (uptrend)", fontColor: t.ink, fillStyle: YANG, strokeStyle: YANG, lineWidth: 7, pointStyle: "line" },
            { text: "Yin (downtrend)", fontColor: t.ink, fillStyle: YIN, strokeStyle: YIN, lineWidth: 2.5, pointStyle: "line" },
          ],
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: columns.length - 1,
        bounds: "data",
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 5 },
        grid: { display: false },
        title: { display: true, text: "Kagi Line Index", color: t.ink, font: { size: 18 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid.replace("0.15", "0.1") },
        title: { display: true, text: CLOSE, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
