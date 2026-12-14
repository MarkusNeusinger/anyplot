// anyplot.ai
// sparkline-basic: Basic Sparkline
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const METRIC = "Metric"; // series name, one sparkline per metric
const WEEK = "Week"; // order of the points within a series
const VALUE = "Value"; // role: values

// Display rules per metric: how its last value reads, and whether a rise is
// good news. A metric not listed here is shown with one decimal, rise = good.
const FORMATS = {
  Revenue: (v) => `$${Math.round(v)}K`,
  "Active Users": (v) => `${v.toFixed(1)}K`,
  "Server Latency": (v) => `${Math.round(v)}ms`,
  "Conversion Rate": (v) => `${v.toFixed(2)}%`,
  "Churn Rate": (v) => `${v.toFixed(2)}%`,
  "New Signups": (v) => `${Math.round(v)}`,
};
const BAD_WHEN_UP = ["Server Latency", "Churn Rate"];

// Data: replace this block with your own records, one object per row
// Six KPI trends as deterministic random walks (the browser has no seeded RNG).
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const walk = (start, drift, volatility) => {
  const values = [start];
  for (let i = 1; i < 26; i += 1) {
    values.push(Math.max(values[i - 1] + drift + (lcg() - 0.5) * volatility, 0));
  }
  return values;
};
const walks = {
  Revenue: walk(180, 3.2, 10),
  "Active Users": walk(38, 0.45, 2.5),
  "Server Latency": walk(180, 1.6, 9),
  "Conversion Rate": walk(2.8, 0.02, 0.25),
  "Churn Rate": walk(4.2, 0.045, 0.3),
  "New Signups": walk(260, 3.8, 22),
};
const data = Object.entries(walks).flatMap(([metric, values]) =>
  values.map((value, i) => ({ [METRIC]: metric, [WEEK]: i + 1, [VALUE]: value })),
);

// Plot: reads only data and the constants above
const metrics = [...new Set(data.map((d) => d[METRIC]))];
const cards = metrics.map((name) => {
  const rows = data.filter((d) => d[METRIC] === name).sort((a, b) => a[WEEK] - b[WEEK]);
  const values = rows.map((d) => d[VALUE]);
  const known = values.filter((v) => v != null);
  const first = known[0];
  const last = known[known.length - 1];
  const deltaPct = ((last - first) / Math.abs(first)) * 100;
  const trendUp = deltaPct >= 0;
  // Brand green for a positive signal, matte red for a negative one: the
  // finance up/down semantic exception of the style guide.
  const good = trendUp !== BAD_WHEN_UP.includes(name);
  return {
    name,
    values,
    last,
    lastIdx: values.lastIndexOf(last),
    firstIdx: values.indexOf(first),
    first,
    deltaPct,
    trendUp,
    text: (FORMATS[name] ?? ((v) => v.toFixed(1)))(last),
    color: good ? t.palette[0] : t.palette[4],
  };
});

// Layout in the harness's CSS mount space (1600x900, drawn at 2x): a grid of
// KPI tiles, each block (text header + sparkline) centered in its cell.
const SIZE = window.ANYPLOT_SIZE;
const COLS = Math.min(3, metrics.length);
const ROWS = Math.ceil(metrics.length / COLS);
const MARGIN = 50;
const GAP = 30;
const CONTENT_TOP = 110;
const CONTENT_BOTTOM = 40;
const CELL_W = (SIZE.width - 2 * MARGIN - (COLS - 1) * GAP) / COLS;
const CELL_H = (SIZE.height - CONTENT_TOP - CONTENT_BOTTOM - (ROWS - 1) * GAP) / ROWS;
const HEADER_H = 84;
const SPARK_H = Math.min(CELL_W / 4, CELL_H - HEADER_H); // 4:1, the wide end of the spec's range
const BLOCK_H = HEADER_H + SPARK_H;

const grid = [];
const xAxis = [];
const yAxis = [];
const series = [];
const graphic = [];

const ring = { color: t.pageBg, borderWidth: 2 };
cards.forEach((card, i) => {
  const x0 = MARGIN + (i % COLS) * (CELL_W + GAP);
  const y0 = CONTENT_TOP + Math.floor(i / COLS) * (CELL_H + GAP) + (CELL_H - BLOCK_H) / 2;
  const right = SIZE.width - (x0 + CELL_W);

  graphic.push(
    { type: "text", left: x0, top: y0 + 6, style: { text: card.name, fontSize: 20, fill: t.inkSoft } },
    // `right` anchors the text's own right edge for auto-sized graphic text.
    { type: "text", right, top: y0 - 4, style: { text: card.text, fontSize: 34, fontWeight: "bold", fill: t.ink } },
    {
      type: "text",
      right,
      top: y0 + 40,
      style: {
        text: `${card.trendUp ? "▲" : "▼"} ${Math.abs(card.deltaPct).toFixed(1)}%`,
        fontSize: 20,
        fill: card.color,
      },
    },
  );

  grid.push({ left: x0 + 6, top: y0 + HEADER_H, width: CELL_W - 12, height: SPARK_H - 6 });
  xAxis.push({
    gridIndex: i,
    type: "category",
    data: card.values.map((_, idx) => idx),
    boundaryGap: false,
    show: false,
  });
  yAxis.push({ gridIndex: i, type: "value", scale: true, show: false, splitLine: { show: false } });
  series.push({
    type: "line",
    xAxisIndex: i,
    yAxisIndex: i,
    data: card.values,
    symbol: "none",
    lineStyle: { width: 2, color: card.color },
    areaStyle: { color: card.color, opacity: 0.14 },
    markPoint: {
      symbol: "circle",
      symbolSize: 11,
      label: { show: false },
      itemStyle: { color: card.color, borderColor: t.pageBg, borderWidth: 2 },
      data: [
        { coord: [card.lastIdx, card.last] }, // latest value: filled dot
        { coord: [card.firstIdx, card.first], symbolSize: 8, itemStyle: { ...ring, color: card.color } }, // first value
        // series max/min: hollow rings, a lighter secondary emphasis
        { type: "max", symbolSize: 8, itemStyle: { ...ring, color: t.pageBg, borderColor: card.color } },
        { type: "min", symbolSize: 8, itemStyle: { ...ring, color: t.pageBg, borderColor: card.color } },
      ],
    },
  });
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "sparkline-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 36,
    textStyle: { color: t.ink, fontSize: 28 },
  },
  grid,
  xAxis,
  yAxis,
  series,
  graphic,
});
