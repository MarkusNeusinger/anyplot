// anyplot.ai
// dashboard-metrics-tiles: Real-Time Dashboard Tiles
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
// Status colors: green good, amber warning, matte red critical (Imprint semantic anchors)
const STATUS_COLOR = {
  good: t.palette[0],
  warning: t.amber,
  critical: t.palette[4],
};

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric_name
const VALUE = "Current value"; // role: current_value
const STEP = "Step"; // role: extra
const HISTORY = "History"; // role: history
const CHANGE = "Change (%)"; // role: change_percent
const STATUS = "Status"; // role: status
const UNIT = "Unit"; // role: extra
const HIGHER_BETTER = "Higher is better"; // role: extra

// Data: replace this block with your own records, one object per metric and time step
// (the tile fields repeat on every row of their metric)
let seed = 42;
function nextRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

function makeHistory(start, end, points, noise) {
  const values = [];
  for (let i = 0; i < points; i += 1) {
    const base = start + ((end - start) * i) / (points - 1);
    values.push(Math.max(0, base + (nextRandom() - 0.5) * 2 * noise));
  }
  values[values.length - 1] = end;
  return values;
}

const metrics = [
  { name: "CPU Usage", value: 45, unit: "%", change: -5, status: "good", higherBetter: false, history: makeHistory(52, 45, 20, 3) },
  { name: "Memory Usage", value: 72, unit: "%", change: 8, status: "warning", higherBetter: false, history: makeHistory(64, 72, 20, 2.5) },
  { name: "Response Time", value: 120, unit: "ms", change: -15, status: "good", higherBetter: false, history: makeHistory(142, 120, 20, 6) },
  { name: "Error Rate", value: 2.3, unit: "%", change: 12, status: "critical", higherBetter: false, history: makeHistory(2.0, 2.3, 20, 0.15) },
  { name: "Active Users", value: 8540, unit: null, change: 6, status: "good", higherBetter: true, history: makeHistory(8020, 8540, 20, 120) },
  { name: "Requests / sec", value: 1240, unit: null, change: -3, status: "warning", higherBetter: true, history: makeHistory(1280, 1240, 20, 25) },
];

const data = metrics.flatMap((m) =>
  m.history.map((reading, step) => ({
    [METRIC]: m.name,
    [STEP]: step,
    [HISTORY]: reading,
    [VALUE]: m.value,
    [UNIT]: m.unit,
    [CHANGE]: m.change,
    [STATUS]: m.status,
    [HIGHER_BETTER]: m.higherBetter,
  })),
);

// Plot: reads only data and the constants above
function formatValue(d) {
  if (d[VALUE] == null) return "–";
  const rounded = Number.isInteger(d[VALUE]) ? d[VALUE] : Math.round(d[VALUE] * 10) / 10;
  return `${rounded.toLocaleString("en-US")}${d[UNIT] ?? ""}`;
}

// One tile per metric, in order of appearance; its rows are the sparkline history
const tiles = [...new Set(data.map((d) => d[METRIC]))].map((name) => data.filter((d) => d[METRIC] === name));

// Layout: 2 columns up to four tiles, otherwise 3
const cols = tiles.length <= 4 ? 2 : 3;
const rows = Math.ceil(tiles.length / cols);
const outerX = size.width * 0.025;
const outerTop = size.height * 0.135;
const outerBottom = size.height * 0.04;
const gutter = size.width * 0.018;

const gridAreaWidth = size.width - 2 * outerX;
const gridAreaHeight = size.height - outerTop - outerBottom;
const tileWidth = (gridAreaWidth - (cols - 1) * gutter) / cols;
const tileHeight = (gridAreaHeight - (rows - 1) * gutter) / rows;

const grids = [];
const xAxes = [];
const yAxes = [];
const series = [];
const graphics = [];

tiles.forEach((tileRows, i) => {
  const d = tileRows[0];
  const col = i % cols;
  const row = Math.floor(i / cols);
  const tileX = outerX + col * (tileWidth + gutter);
  const tileY = outerTop + row * (tileHeight + gutter);
  const statusColor = STATUS_COLOR[d[STATUS]] ?? t.palette[1];
  const change = d[CHANGE];
  const favorable = change != null && (d[HIGHER_BETTER] ? change > 0 : change < 0);
  const changeColor = favorable ? t.palette[0] : t.palette[4];
  const arrow = change != null && change >= 0 ? "▲" : "▼";
  const history = tileRows.map((r) => r[HISTORY]);

  // Card background
  graphics.push({
    type: "rect",
    left: tileX,
    top: tileY,
    shape: { width: tileWidth, height: tileHeight, r: 14 },
    style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1.5 },
    z: 1,
  });

  // Status dot
  graphics.push({
    type: "circle",
    left: tileX + tileWidth - 30,
    top: tileY + 26,
    shape: { r: 8 },
    style: { fill: statusColor },
    z: 2,
  });

  // Metric label
  graphics.push({
    type: "text",
    left: tileX + 26,
    top: tileY + 20,
    style: { text: String(d[METRIC]), fill: t.inkSoft, font: "600 17px sans-serif" },
    z: 2,
  });

  // Big value
  graphics.push({
    type: "text",
    left: tileX + 26,
    top: tileY + 46,
    style: { text: formatValue(d), fill: t.ink, font: "700 46px sans-serif" },
    z: 2,
  });

  // Change indicator
  graphics.push({
    type: "text",
    left: tileX + 26,
    top: tileY + 106,
    style: {
      text: change == null ? "" : `${arrow} ${Math.abs(change)}%`,
      fill: changeColor,
      font: "600 20px sans-serif",
    },
    z: 2,
  });

  // Sparkline grid (fills the remaining tile space below the change indicator)
  grids.push({
    left: tileX + 24,
    top: tileY + 148,
    width: tileWidth - 48,
    height: tileHeight - 148 - 22,
  });
  xAxes.push({
    type: "category",
    gridIndex: i,
    show: false,
    boundaryGap: false,
    data: history.map((_, idx) => idx),
  });
  yAxes.push({
    type: "value",
    gridIndex: i,
    show: false,
    min: (val) => val.min - (val.max - val.min) * 0.15,
    max: (val) => val.max + (val.max - val.min) * 0.15,
  });
  series.push({
    type: "line",
    xAxisIndex: i,
    yAxisIndex: i,
    data: history,
    showSymbol: false,
    smooth: false,
    lineStyle: { color: statusColor, width: 3 },
    areaStyle: { color: statusColor, opacity: 0.12 },
  });
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "dashboard-metrics-tiles · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: grids,
  xAxis: xAxes,
  yAxis: yAxes,
  series,
  graphic: graphics,
});
