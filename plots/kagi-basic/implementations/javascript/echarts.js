// anyplot.ai
// kagi-basic: Basic Kagi Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Price ($)"; // role: close

// Constants
const REVERSAL_PCT = 0.04; // reversal amount that turns a Kagi line

// Data
// Daily closing prices via a fixed-seed LCG random walk with mild upward drift.
const makeRng = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};
const rand = makeRng(42);
const startDay = Date.UTC(2024, 0, 1);
const walk = [128.5];
for (let i = 1; i < 260; i++) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  walk.push(walk[i - 1] * (1 + 0.0005 + 0.017 * z));
}
const data = walk.map((close, i) => ({
  [DATE]: new Date(startDay + i * 86400000).toISOString().slice(0, 10),
  [CLOSE]: close,
}));

// Plot
// Kagi construction: reversal-threshold swing filter
// A new Kagi column only forms once price moves `REVERSAL_PCT` against the
// current trend; small moves within the threshold are absorbed into the
// running high/low, filtering out time-based noise.
const kagiColumns = [];
const closes = data.map((d) => d[CLOSE]);
let columnBase = closes[0];
let direction = null;
let extreme = closes[0];
for (let i = 1; i < closes.length; i++) {
  const price = closes[i];
  if (direction === null) {
    if (price >= columnBase * (1 + REVERSAL_PCT)) {
      direction = "up";
      extreme = price;
    } else if (price <= columnBase * (1 - REVERSAL_PCT)) {
      direction = "down";
      extreme = price;
    }
    continue;
  }
  if (direction === "up") {
    if (price > extreme) {
      extreme = price;
    } else if (price <= extreme * (1 - REVERSAL_PCT)) {
      kagiColumns.push({ dir: "up", from: columnBase, to: extreme });
      columnBase = extreme;
      direction = "down";
      extreme = price;
    }
  } else {
    if (price < extreme) {
      extreme = price;
    } else if (price >= extreme * (1 + REVERSAL_PCT)) {
      kagiColumns.push({ dir: "down", from: columnBase, to: extreme });
      columnBase = extreme;
      direction = "up";
      extreme = price;
    }
  }
}
kagiColumns.push({ dir: direction || "up", from: columnBase, to: extreme });

// Flatten columns into drawable segments. A Kagi line turns thick (yang) where
// it rises above the previous shoulder and thin (yin) where it falls below the
// previous waist, so a column that breaks that level is split there. The
// horizontal shoulder/waist keeps the state the line had when it reached it.
const segments = [];
let yang = kagiColumns[0].dir === "up";
for (let i = 0; i < kagiColumns.length; i++) {
  const y0 = i === 0 ? kagiColumns[0].from : kagiColumns[i - 1].to;
  const y1 = kagiColumns[i].to;
  const up = kagiColumns[i].dir === "up";
  const level = i === 0 ? null : i === 1 ? kagiColumns[0].from : kagiColumns[i - 2].to;
  const breaks = level !== null && (up ? !yang && y1 > level : yang && y1 < level);
  if (breaks) {
    segments.push({ kind: "v", x: i, y0, y1: level, yang });
    yang = up;
    segments.push({ kind: "v", x: i, y0: level, y1, yang });
  } else {
    segments.push({ kind: "v", x: i, y0, y1, yang });
  }
  if (i < kagiColumns.length - 1) {
    segments.push({ kind: "h", x0: i, x1: i + 1, y: y1, yang });
  }
}

const allPrices = kagiColumns.flatMap((c) => [c.from, c.to]);
const priceMin = Math.min(...allPrices);
const priceMax = Math.max(...allPrices);
const pricePad = (priceMax - priceMin) * 0.08;

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "kagi-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 40,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: [
      { name: "Yang (Uptrend)", icon: "path://M0,0H26V7H0Z" },
      { name: "Yin (Downtrend)", icon: "path://M0,0H26V2.5H0Z" },
    ],
    top: 95,
    left: "center",
    itemGap: 48,
    itemWidth: 26,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 120, right: 70, top: 165, bottom: 100 },
  xAxis: {
    type: "value",
    name: "Kagi Line Index",
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: -0.5,
    max: kagiColumns.length - 0.5,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: CLOSE,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    min: priceMin - pricePad,
    max: priceMax + pricePad,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `$${v.toFixed(0)}` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Yang (Uptrend)",
      type: "line",
      data: [],
      showSymbol: false,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 7, cap: "round" },
      itemStyle: { color: t.palette[0] },
    },
    {
      name: "Yin (Downtrend)",
      type: "line",
      data: [],
      showSymbol: false,
      symbol: "none",
      lineStyle: { color: t.palette[4], width: 2.5, cap: "round" },
      itemStyle: { color: t.palette[4] },
    },
    {
      name: "Kagi",
      type: "custom",
      encode: { x: 0, y: 1 },
      data: segments.map((s) =>
        s.kind === "v" ? [s.x, (s.y0 + s.y1) / 2] : [(s.x0 + s.x1) / 2, s.y]
      ),
      renderItem: (params, api) => {
        const seg = segments[params.dataIndex];
        const color = seg.yang ? t.palette[0] : t.palette[4];
        const lineWidth = seg.yang ? 7 : 2.5;
        const p0 = seg.kind === "v" ? api.coord([seg.x, seg.y0]) : api.coord([seg.x0, seg.y]);
        const p1 = seg.kind === "v" ? api.coord([seg.x, seg.y1]) : api.coord([seg.x1, seg.y]);
        return {
          type: "line",
          shape: { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1] },
          style: { stroke: color, lineWidth, lineCap: "round" },
        };
      },
    },
  ],
});
