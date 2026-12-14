// anyplot.ai
// renko-basic: Basic Renko Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const UP_COLOR = t.palette[0]; // "#009E73" — bullish brick, ALWAYS Imprint position 1
const DOWN_COLOR = "#AE3030"; // Imprint position 5 — semantic anchor for bearish/loss

// Tiny fixed-seed LCG — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Constants
const BRICK_SIZE = 2; // fixed $2 price move per brick

// Columns: set these to your data's column names
const DATE = "date"; // role: date
const CLOSE = "close"; // role: close

// Data: replace this block with your own daily closes, one object per row
const rng = makeLcg(42);
const numDays = 220;
const start = Date.UTC(2024, 0, 2);
let price = 150;
const data = Array.from({ length: numDays }, (_, i) => {
  if (i > 0) price += (rng() - 0.5) * 3 + 0.08; // slight upward drift random walk
  return { [DATE]: new Date(start + i * 86400000).toISOString().slice(0, 10), [CLOSE]: price };
});

// Plot: Renko conversion — classic rule: a brick continues the trend once price
// has moved a full BRICK_SIZE past the last brick's far edge, and a reversal
// needs a move of one brick beyond the last brick's near edge, so a reversal
// brick sits one brick below (or above) the previous one, never beside it.
const closes = data.map((d) => d[CLOSE]);
const bricks = [];
let lastLow = Math.round(closes[0] / BRICK_SIZE) * BRICK_SIZE;
let lastHigh = lastLow;
for (let i = 1; i < closes.length; i++) {
  const close = closes[i];
  while (close - lastHigh >= BRICK_SIZE) {
    lastLow = lastHigh;
    lastHigh += BRICK_SIZE;
    bricks.push({ low: lastLow, high: lastHigh, direction: 1 });
  }
  while (lastLow - close >= BRICK_SIZE) {
    lastHigh = lastLow;
    lastLow -= BRICK_SIZE;
    bricks.push({ low: lastLow, high: lastHigh, direction: -1 });
  }
}

const brickData = bricks.map((b, i) => [i, b.low, b.high, b.direction]);
const priceLow = Math.min(...bricks.map((b) => b.low));
const priceHigh = Math.max(...bricks.map((b) => b.high));
const pricePadding = BRICK_SIZE * 3;

// --- Init --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------
// Bricks are drawn with a custom series (renderItem) so every brick is a
// uniform rectangle with a small gap between neighbors — a plain bar series
// cannot start each bar at an arbitrary "low" baseline.
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "renko-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 90, right: 60, top: 90, bottom: 70 },
  xAxis: {
    type: "value",
    name: "Brick Index",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: -0.5,
    max: brickData.length - 0.5,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      showMinLabel: false,
      showMaxLabel: false,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Price ($)",
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: priceLow - pricePadding,
    max: priceHigh + pricePadding,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  legend: {
    top: 40,
    right: 60,
    itemWidth: 22,
    itemHeight: 22,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  series: [
    { name: "Bullish", direction: 1, fill: UP_COLOR, stroke: UP_COLOR },
    { name: "Bearish (hollow)", direction: -1, fill: t.pageBg, stroke: DOWN_COLOR },
  ].map((s) => ({
    type: "custom",
    name: s.name,
    // api.style() takes fill and outline from the series' itemStyle
    itemStyle: { color: s.fill, borderColor: s.stroke, borderWidth: 3 },
    renderItem: (params, api) => {
      const idx = api.value(0);
      const gap = 0.12; // fraction of one brick-width kept as a visual gap
      const topLeft = api.coord([idx - 0.5 + gap, api.value(2)]);
      const bottomRight = api.coord([idx + 0.5 - gap, api.value(1)]);
      return {
        type: "rect",
        shape: {
          x: topLeft[0],
          y: topLeft[1],
          width: bottomRight[0] - topLeft[0],
          height: bottomRight[1] - topLeft[1],
        },
        style: api.style(),
      };
    },
    encode: { x: 0, y: [1, 2] },
    data: brickData.filter((b) => b[3] === s.direction),
  })),
});
