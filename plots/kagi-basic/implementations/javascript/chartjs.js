// anyplot.ai
// kagi-basic: Basic Kagi Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

// Yang/yin: a column turns thick where it rises above the prior shoulder and
// thin where it falls below the prior waist. The first column has no prior
// pivot to compare against, so it starts thick (yang) by convention. The
// vertical is split at the crossing price, so the weight changes there.
// Each point carries the weight of the segment that ends at it.
let thick = true;
const kagiPoints = [{ x: 0, y: pivots[0].price, thick }];
for (let k = 0; k < pivots.length - 1; k++) {
  const to = pivots[k + 1];
  const up = to.price > pivots[k].price;
  const prior = k >= 1 ? pivots[k - 1] : null;
  const wasThick = thick;
  if (prior) {
    if (up && to.price > prior.price) thick = true;
    if (!up && to.price < prior.price) thick = false;
  }
  if (thick !== wasThick) kagiPoints.push({ x: k, y: prior.price, thick: wasThick });
  kagiPoints.push({ x: k, y: to.price, thick });
  if (k < pivots.length - 2) kagiPoints.push({ x: k + 1, y: to.price, thick });
}
const nColumns = pivots.length - 1;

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
        clip: false,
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
    layout: { padding: { left: 10, right: 10 } },
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      tooltip: {
        callbacks: {
          title: (items) => `Kagi line ${Math.floor(items[0].parsed.x) + 1}`,
          label: (item) => `${CLOSE}: ${item.parsed.y.toFixed(2)} · ${kagiPoints[item.dataIndex].thick ? "yang" : "yin"}`,
        },
      },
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
        onClick: () => {}, // the two entries are a key for line weight, not dataset toggles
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
        max: nColumns - 1,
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
