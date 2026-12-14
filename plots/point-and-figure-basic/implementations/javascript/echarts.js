// anyplot.ai
// point-and-figure-basic: Point and Figure Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Constants
const BOX_SIZE = 2; // price units per box
const REVERSAL = 3; // boxes needed to start a column in the opposite direction

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const HIGH = "High ($)"; // role: high
const LOW = "Low ($)"; // role: low
const CLOSE = "Price ($)"; // role: close

// Data: replace this block with your own records, one object per trading day
// Simulated daily closes of a mid-cap tech stock: a deterministic LCG drives a
// regime-switching random walk, so the price alternates between multi-week swings.
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rnd = makeLcg(391);
const simulated = [];
let price = 100;
let regime = 1;
let regimeDaysLeft = 0;
for (let i = 0; i < 280; i++) {
  regimeDaysLeft -= 1;
  if (regimeDaysLeft <= 0) {
    regime = (rnd() - 0.5) * 2;
    regimeDaysLeft = 8 + Math.floor(rnd() * 12);
  }
  price += regime * 0.35 + (rnd() - 0.5) * 3.2;
  price = Math.max(20, price);
  simulated.push(Math.round(price * 100) / 100);
}
const day = new Date(Date.UTC(2024, 0, 2));
const data = simulated.map((close, i) => {
  while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
  const prev = i > 0 ? simulated[i - 1] : close;
  const row = {
    [DATE]: day.toISOString().slice(0, 10),
    [HIGH]: Math.max(close, prev),
    [LOW]: Math.min(close, prev),
    [CLOSE]: close,
  };
  day.setUTCDate(day.getUTCDate() + 1);
  return row;
});

// Plot: reads only data and the constants above
// --- Point-and-figure column construction -----------------------------------
// State machine per close: no direction yet -> start a column; same direction ->
// extend it; opposite move of REVERSAL boxes or more -> close it and start the next.
const closes = data.map((d) => d[CLOSE]);
const priceToBox = (p) => Math.round(p / BOX_SIZE);

const columns = [];
let direction = null; // "up" | "down"
let boxes = [priceToBox(closes[0])];
for (let i = 1; i < closes.length; i++) {
  const box = priceToBox(closes[i]);
  const lastBox = boxes[boxes.length - 1];
  if (direction === null) {
    if (box > lastBox) {
      for (let b = lastBox + 1; b <= box; b++) boxes.push(b);
      direction = "up";
    } else if (box < lastBox) {
      for (let b = lastBox - 1; b >= box; b--) boxes.push(b);
      direction = "down";
    }
  } else if (direction === "up") {
    if (box > lastBox) {
      for (let b = lastBox + 1; b <= box; b++) boxes.push(b);
    } else if (box <= lastBox - REVERSAL) {
      columns.push({ direction, boxes });
      const start = lastBox - 1;
      boxes = [];
      for (let b = start; b >= box; b--) boxes.push(b);
      direction = "down";
    }
  } else {
    if (box < lastBox) {
      for (let b = lastBox - 1; b >= box; b--) boxes.push(b);
    } else if (box >= lastBox + REVERSAL) {
      columns.push({ direction, boxes });
      const start = lastBox + 1;
      boxes = [];
      for (let b = start; b <= box; b++) boxes.push(b);
      direction = "up";
    }
  }
}
columns.push({ direction, boxes });

// --- Chart-ready points -------------------------------------------------
const risingPoints = []; // X — rising columns
const fallingPoints = []; // O — falling columns
let globalMinBox = Infinity;
let globalMaxBox = -Infinity;
let bottomColumn = 0;
let topColumn = 0;
// Category-axis x-values must match the category strings exactly — a plain
// number is treated as a 0-based category *index*, which silently drops the
// last column and shifts every other column by one.
columns.forEach((col, colIndex) => {
  const colNumber = colIndex + 1;
  const target = col.direction === "up" ? risingPoints : fallingPoints;
  col.boxes.forEach((b) => {
    target.push([String(colNumber), b * BOX_SIZE]);
    if (b < globalMinBox) {
      globalMinBox = b;
      bottomColumn = colNumber;
    }
    if (b > globalMaxBox) {
      globalMaxBox = b;
      topColumn = colNumber;
    }
  });
});

// Bullish support line: a classic P&F trend line anchored on the deepest
// reversal low, rising at the canonical 45-degree rate of one box per column.
const supportStart = [String(bottomColumn), globalMinBox * BOX_SIZE];
const supportEnd = [
  String(columns.length),
  (globalMinBox + (columns.length - bottomColumn)) * BOX_SIZE,
];

// Bearish resistance line: mirrors the support line's construction, anchored
// on the highest reversal high and descending at the same 45-degree rate.
const resistanceStart = [String(topColumn), globalMaxBox * BOX_SIZE];
const resistanceEnd = [
  String(columns.length),
  (globalMaxBox - (columns.length - topColumn)) * BOX_SIZE,
];

// --- Option -------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "point-and-figure-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    top: 56,
    itemWidth: 34,
    itemHeight: 20,
    // Series markers are transparent (only the X/O label glyph is visible), so the
    // X/O entries draw the glyphs themselves; the trend-line entries inherit their
    // line style (dashed support, dotted resistance) from the series.
    data: [
      {
        name: "Rising (X)",
        icon: "path://M10,0 L50,40 L90,0 L100,10 L60,50 L100,90 L90,100 L50,60 L10,100 L0,90 L40,50 L0,10 Z",
        itemStyle: { color: t.palette[0] },
      },
      {
        name: "Falling (O)",
        icon: "circle",
        itemStyle: { color: "transparent", borderColor: t.palette[4], borderWidth: 3 },
      },
      "Bullish support (45°)",
      "Bearish resistance (45°)",
    ],
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 110, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "category",
    name: "Column (price reversal)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    data: columns.map((_, i) => String(i + 1)),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: CLOSE,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    min: (globalMinBox - 2) * BOX_SIZE,
    max: (globalMaxBox + 1) * BOX_SIZE,
    interval: BOX_SIZE,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Rising (X)",
      type: "scatter",
      data: risingPoints,
      symbol: "circle",
      symbolSize: 30,
      itemStyle: { color: "transparent" },
      label: {
        show: true,
        position: "inside",
        formatter: "X",
        fontSize: 26,
        fontWeight: 700,
        color: t.palette[0],
      },
      tooltip: { valueFormatter: (v) => `$${v}` },
      z: 3,
    },
    {
      name: "Falling (O)",
      type: "scatter",
      data: fallingPoints,
      symbol: "circle",
      symbolSize: 30,
      itemStyle: { color: "transparent" },
      label: {
        show: true,
        position: "inside",
        formatter: "O",
        fontSize: 26,
        fontWeight: 700,
        color: t.palette[4],
      },
      tooltip: { valueFormatter: (v) => `$${v}` },
      z: 3,
    },
    {
      name: "Bullish support (45°)",
      type: "line",
      data: [supportStart, supportEnd],
      showSymbol: false,
      lineStyle: { color: t.inkSoft, width: 2, type: "dashed" },
      itemStyle: { color: t.inkSoft },
      z: 2,
      tooltip: { show: false },
    },
    {
      name: "Bearish resistance (45°)",
      type: "line",
      data: [resistanceStart, resistanceEnd],
      showSymbol: false,
      lineStyle: { color: t.inkSoft, width: 2, type: "dotted" },
      itemStyle: { color: t.inkSoft },
      z: 2,
      tooltip: { show: false },
    },
  ],
});
