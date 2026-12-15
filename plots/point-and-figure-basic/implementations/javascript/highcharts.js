// anyplot.ai
// point-and-figure-basic: Point and Figure Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const HIGH = "High ($)"; // role: high
const LOW = "Low ($)"; // role: low
const CLOSE = "Close ($)"; // role: close

// Constants: P&F reversal rule
const REVERSAL_BOXES = 3;

// Data: synthetic daily prices over ~1 trading year (deterministic LCG)
function lcg(seed) {
  let state = seed;
  return function rand() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);

// Short alternating-direction legs (strict sign flip each leg) so the box
// conversion produces a genuine zigzag of many columns.
const segments = [];
for (let s = 0, dir = 1; s < 20; s++, dir *= -1) {
  const days = 8 + Math.floor(rand() * 8);
  const magnitude = 0.7 + rand() * 0.9;
  segments.push({ days, drift: dir * magnitude, vol: 1.6 + rand() * 0.8 });
}

const data = (() => {
  const rows = [];
  let price = 148;
  let day = Date.UTC(2024, 0, 2);
  segments.forEach(({ days, drift, vol }) => {
    for (let i = 0; i < days; i++) {
      price += drift + (rand() - 0.5) * vol;
      const close = Math.max(price, 5);
      while ([0, 6].includes(new Date(day).getUTCDay())) day += 86400000;
      rows.push({
        [DATE]: new Date(day).toISOString().slice(0, 10),
        [HIGH]: close + rand() * 1.2,
        [LOW]: close - rand() * 1.2,
        [CLOSE]: close,
      });
      day += 86400000;
    }
  });
  return rows;
})();

// Plot: box size follows the price range (about 1/22 of it), so other data keeps a similar grid
const closes = data.map((d) => d[CLOSE]).filter((v) => v != null);
const rawBox = (Math.max(...closes) - Math.min(...closes)) / 22 || 1;
const boxMagnitude = 10 ** Math.floor(Math.log10(rawBox));
const BOX_SIZE = boxMagnitude * ([1, 2, 5, 10].find((m) => m * boxMagnitude >= rawBox * 0.75) ?? 10);

// Close-only point & figure box conversion (classic 1-box / 3-box rule)
const boxOf = (p) => Math.round(p / BOX_SIZE);
const boxes = data.map((d) => boxOf(d[CLOSE]));
const columns = [];
let direction = 0; // 0 undetermined, 1 = X column (rising), -1 = O column (falling)
let currentBox = boxes[0];
let column = { direction: 0, boxes: [currentBox] };
const extend = (to) => {
  const step = to > currentBox ? 1 : -1;
  for (let b = currentBox + step; b !== to + step; b += step) column.boxes.push(b);
  currentBox = to;
};
const turn = (to, dir) => {
  columns.push(column);
  column = { direction: dir, boxes: [] };
  direction = dir;
  extend(to);
};
boxes.slice(1).forEach((box) => {
  if (direction === 0) {
    if (box !== currentBox) {
      direction = box > currentBox ? 1 : -1;
      column.direction = direction;
      extend(box);
    }
  } else if ((box - currentBox) * direction > 0) {
    extend(box);
  } else if ((currentBox - box) * direction >= REVERSAL_BOXES) {
    turn(box, -direction);
  }
});
columns.push(column);

// One scatter series per symbol; the dataLabels ARE the glyphs
const xPoints = [];
const oPoints = [];
columns.forEach((col, colIndex) => {
  col.boxes.forEach((box) => {
    (col.direction === 1 ? xPoints : oPoints).push([colIndex, box * BOX_SIZE]);
  });
});

// 45-degree support / resistance projections (1 box per column) from the extreme pivots
const lastCol = columns.length - 1;
const lows = columns.map((c) => Math.min(...c.boxes));
const highs = columns.map((c) => Math.max(...c.boxes));
const supportCol = lows.indexOf(Math.min(...lows));
const resistanceCol = highs.indexOf(Math.max(...highs));
const span = Math.min(12, lastCol - Math.min(supportCol, resistanceCol));
const supportLine = Array.from({ length: span + 1 }, (_, i) => [supportCol + i, (lows[supportCol] + i) * BOX_SIZE]).filter(
  ([x]) => x <= lastCol,
);
const resistanceLine = Array.from({ length: span + 1 }, (_, i) => [
  resistanceCol + i,
  (highs[resistanceCol] - i) * BOX_SIZE,
]).filter(([x]) => x <= lastCol);

// Semantic exception (default-style-guide.md): bullish/bearish reads as
// green/red, so X columns keep Imprint position 1 and O columns use the
// matte-red semantic anchor.
const RISING = t.palette[0];
const FALLING = "#AE3030";
const tickStep = Math.max(1, Math.ceil((lastCol + 1) / 15));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "point-and-figure-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Box size $${BOX_SIZE} · ${REVERSAL_BOXES}-box reversal`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: {
      text: "Column (price reversals — not time)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: -0.5,
    max: lastCol + 0.5,
    tickInterval: tickStep,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Price ($)", style: { color: t.inkSoft, fontSize: "16px" } },
    tickInterval: BOX_SIZE,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    // The series have no markers, so the legend key is the series' own glyph in its color
    useHTML: true,
    symbolWidth: 0,
    symbolPadding: 0,
    labelFormatter() {
      const glyph = this.options.dataLabels.format;
      return `<span style="color:${this.color};font-weight:700;font-size:18px;margin-right:8px">${glyph}</span>${this.name}`;
    },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "Column {point.x} · ${point.y}",
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { enabled: false },
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        verticalAlign: "middle",
        align: "center",
        y: 1,
        padding: 0,
        style: { fontWeight: "700", fontSize: "14px", textOutline: "none" },
      },
    },
  },
  series: [
    {
      name: "Rising (X)",
      type: "scatter",
      data: xPoints,
      color: RISING,
      dataLabels: { format: "X", style: { color: RISING } },
    },
    {
      name: "Falling (O)",
      type: "scatter",
      data: oPoints,
      color: FALLING,
      dataLabels: { format: "O", style: { color: FALLING } },
    },
    {
      name: "Support (45°)",
      type: "line",
      data: supportLine,
      color: t.inkSoft,
      dashStyle: "Dash",
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Resistance (45°)",
      type: "line",
      data: resistanceLine,
      color: t.inkSoft,
      dashStyle: "Dash",
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
  ],
});
