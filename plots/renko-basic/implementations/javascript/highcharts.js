// anyplot.ai
// renko-basic: Basic Renko Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants: the brick size is a parameter of the Renko construction
const BRICK_SIZE = 4;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const CLOSE = "Close price ($)";  // role: close

// Data: replace this block with your own records, one object per row
// (synthetic daily closing prices, deterministic LCG with trending segments)
const data = (() => {
  const rows = [];
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
  const segments = [
    { steps: 45, drift: 0.9 },
    { steps: 35, drift: -0.75 },
    { steps: 50, drift: 0.55 },
    { steps: 40, drift: -1.05 },
    { steps: 50, drift: 0.85 },
  ];
  let price = 150;
  const day = Date.UTC(2024, 0, 1);
  rows.push({ [DATE]: new Date(day).toISOString().slice(0, 10), [CLOSE]: price });
  for (const seg of segments) {
    for (let i = 0; i < seg.steps; i++) {
      price += seg.drift + (rand() - 0.5) * 2.2;
      rows.push({
        [DATE]: new Date(day + rows.length * 86400000).toISOString().slice(0, 10),
        [CLOSE]: price,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Renko bricks: fixed price step, direction reverses on trend change
const closingPrices = data.map((d) => d[CLOSE]).filter((v) => v != null);
const bricks = [];
// The last brick spans [brickLow, brickHigh]. A brick in the same direction needs a
// move of one brick from its far end; a reversal brick starts at the near end and
// needs a move of two bricks from the far end.
let brickLow = closingPrices[0];
let brickHigh = closingPrices[0];
for (let i = 1; i < closingPrices.length; i++) {
  const close = closingPrices[i];
  while (close >= brickHigh + BRICK_SIZE) {
    bricks.push({ direction: "up", low: brickHigh });
    brickLow = brickHigh;
    brickHigh += BRICK_SIZE;
  }
  while (close <= brickLow - BRICK_SIZE) {
    bricks.push({ direction: "down", low: brickLow - BRICK_SIZE });
    brickHigh = brickLow;
    brickLow -= BRICK_SIZE;
  }
}

const yMin = Math.floor((Math.min(...bricks.map((b) => b.low)) - BRICK_SIZE) / BRICK_SIZE) * BRICK_SIZE;
const yMax = Math.ceil((Math.max(...bricks.map((b) => b.low)) + BRICK_SIZE) / BRICK_SIZE) * BRICK_SIZE;

// --- Chart -------------------------------------------------------------
// Each brick is a BRICK_SIZE-tall point of a stacked column series, lifted to
// its price level by a transparent base series below it.
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "renko-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Brick size: $${BRICK_SIZE.toFixed(2)} · ${bricks.length} bricks`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0.5,
    max: bricks.length + 0.5,
    tickInterval: Math.ceil(bricks.length / 18),
    title: { text: "Brick Sequence", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    title: { text: CLOSE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  tooltip: {
    useHTML: false,
    formatter() {
      const b = bricks[this.point.x - 1];
      return `Brick ${this.point.x} (${b.direction === "up" ? "bullish" : "bearish"}): $${b.low.toFixed(2)} – $${(b.low + BRICK_SIZE).toFixed(2)}`;
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } } },
    column: { stacking: "normal", pointPadding: 0.11, groupPadding: 0, borderWidth: 0, borderRadius: 2 },
  },
  series: [
    {
      name: "Base",
      data: bricks.map((b, i) => [i + 1, b.low]),
      color: "transparent",
      showInLegend: false,
      enableMouseTracking: false,
    },
    {
      name: "Bullish",
      data: bricks.map((b, i) => [i + 1, b.direction === "up" ? BRICK_SIZE : null]),
      color: t.palette[0],
    },
    {
      name: "Bearish",
      data: bricks.map((b, i) => [i + 1, b.direction === "down" ? BRICK_SIZE : null]),
      color: t.palette[4],
    },
  ],
});
