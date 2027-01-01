// anyplot.ai
// renko-basic: Basic Renko Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const BRICK_SIZE = 2; // price move that earns one brick

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close ($)"; // role: close

// Deterministic generator (the browser has no seeded RNG)
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(20240315);
let price = 100;

// Data: price walk with alternating trend regimes, one record per day
const data = Array.from({ length: 260 }, (_, day) => {
  const regime = Math.floor(day / 30) % 2 === 0 ? 1 : -1;
  price += regime * 0.35 + (rand() - 0.5) * 2.4;
  return { [DATE]: new Date(Date.UTC(2024, 0, 2) + day * 86400000).toISOString(), [CLOSE]: price };
});

// Plot: Renko bricks (fixed brick size, a new brick only on a BRICK_SIZE move)
const bricks = [];
let lastBrickClose = data[0][CLOSE];
let lastDirection = 0;
for (const d of data.slice(1)) {
  // A reversal needs 2 x BRICK_SIZE from the last close: the new brick opens at the previous brick's open.
  const move = () => d[CLOSE] - lastBrickClose;
  const needed = (dir) => (lastDirection !== 0 && dir !== lastDirection ? 2 : 1) * BRICK_SIZE;
  while (Math.abs(move()) >= needed(Math.sign(move()))) {
    const direction = Math.sign(move());
    const open = lastDirection !== 0 && direction !== lastDirection ? lastBrickClose - lastDirection * BRICK_SIZE : lastBrickClose;
    const newClose = open + direction * BRICK_SIZE;
    bricks.push({ open, close: newClose, direction, date: d[DATE] });
    lastBrickClose = newClose;
    lastDirection = direction;
  }
}

const labels = bricks.map((b) =>
  new Date(b.date).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" })
);
const values = bricks.map((b) => [Math.min(b.open, b.close), Math.max(b.open, b.close)]);

// Price range is far from zero: anchor the axis to the brick range, not the origin.
const allPrices = bricks.flatMap((b) => [b.open, b.close]);
const lo = allPrices.reduce((m, v) => Math.min(m, v), Infinity);
const hi = allPrices.reduce((m, v) => Math.max(m, v), -Infinity);
const TICK_STEP = 5;
const yMin = Math.floor((lo - BRICK_SIZE / 2) / TICK_STEP) * TICK_STEP;
const yMax = Math.ceil((hi + BRICK_SIZE / 2) / TICK_STEP) * TICK_STEP;

// Finance semantic exception (default-style-guide.md): up -> Imprint green, down -> Imprint red
const BULLISH = t.palette[0];
const BEARISH = t.palette[4];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Brick",
        data: values,
        backgroundColor: (ctx) => (bricks[ctx.dataIndex].direction === 1 ? BULLISH : BEARISH),
        borderWidth: 0,
        barPercentage: 0.82,
        categoryPercentage: 0.92,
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
        text: "renko-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: `Brick size: $${BRICK_SIZE}`,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 16 },
      },
      tooltip: {
        callbacks: {
          title: (items) => `Brick closed ${labels[items[0].dataIndex]}`,
          label: (item) => {
            const b = bricks[item.dataIndex];
            return `${b.direction === 1 ? "Bullish" : "Bearish"}: open $${b.open.toFixed(0)}, close $${b.close.toFixed(0)}`;
          },
        },
      },
      legend: {
        display: true,
        // The legend is only a key (its entries carry no dataset index): a click does nothing.
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            { text: "Bullish (up)", fillStyle: BULLISH, strokeStyle: BULLISH, lineWidth: 0, fontColor: t.ink },
            { text: "Bearish (down)", fillStyle: BEARISH, strokeStyle: BEARISH, lineWidth: 0, fontColor: t.ink },
          ],
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: true, maxTicksLimit: 14, maxRotation: 0 },
        grid: { display: false },
        title: { display: true, text: "Brick close date (est.)", color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yMin,
        max: yMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: TICK_STEP },
        grid: { color: t.grid },
        title: { display: true, text: "Price ($)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
