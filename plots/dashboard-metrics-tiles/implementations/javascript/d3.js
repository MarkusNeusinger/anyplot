// anyplot.ai
// dashboard-metrics-tiles: Real-Time Dashboard Tiles
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const GOOD = t.palette[0]; // #009E73 — brand green, also "favorable / good" anchor
const WARNING = t.amber; // #DDCC77
const CRITICAL = t.palette[4]; // #AE3030 — matte red, semantic anchor for bad/error
const STATUS_COLOR = { good: GOOD, warning: WARNING, critical: CRITICAL };
// Shape-coded per status (circle/triangle/square) so meaning survives without color — CVD-safe.
const STATUS_SYMBOL = {
  good: d3.symbolCircle,
  warning: d3.symbolTriangle,
  critical: d3.symbolSquare,
};

// Constants
const CRITICAL_STATUS = "critical"; // the status that gets the emphasized tile

// Columns: set these to your data's column names
const METRIC = "Metric"; // role: metric_name
const VALUE = "Current value"; // role: current_value
const UNIT = "Unit"; // unit printed after the value
const PERIOD = "Period"; // position of the value in the history
const HISTORY = "History"; // role: history
const CHANGE = "Change (%)"; // role: change_percent
const STATUS = "Status"; // role: status
const FAVORABLE = "Favorable change"; // favorable: whether the change direction is good news

// Data: a snapshot of an operations dashboard, one row per metric and period
// (the last period is the current value). FAVORABLE is independent of STATUS
// (the current absolute level).
const snapshot = [
  { name: "CPU Usage", value: 45, unit: "%", history: [58, 55, 60, 52, 54, 49, 51, 47, 50, 46, 48, 45, 47, 45], change: -5.2, favorable: true, status: "good" },
  { name: "Memory", value: 72, unit: "%", history: [58, 60, 62, 61, 64, 66, 65, 68, 67, 70, 69, 71, 70, 72], change: 8.1, favorable: false, status: "warning" },
  { name: "Response Time", value: 120, unit: "ms", history: [155, 150, 148, 142, 138, 135, 130, 128, 125, 122, 124, 121, 118, 120], change: -15.3, favorable: true, status: "good" },
  { name: "Error Rate", value: 0.8, unit: "%", history: [0.5, 0.6, 0.5, 0.7, 0.6, 0.8, 0.7, 0.9, 0.7, 0.8, 0.9, 0.7, 0.8, 0.8], change: 2.1, favorable: false, status: "warning" },
  { name: "Throughput", value: 1240, unit: "req/s", history: [980, 1010, 1040, 1020, 1080, 1100, 1090, 1150, 1130, 1180, 1200, 1190, 1220, 1240], change: 12.4, favorable: true, status: "good" },
  { name: "Disk I/O", value: 89, unit: "%", history: [65, 68, 70, 72, 75, 74, 78, 80, 82, 81, 85, 84, 87, 89], change: 18.7, favorable: false, status: "critical" },
];
const data = snapshot.flatMap((m) =>
  m.history.map((h, i) => ({
    [METRIC]: m.name,
    [VALUE]: m.value,
    [UNIT]: m.unit,
    [PERIOD]: i,
    [HISTORY]: h,
    [CHANGE]: m.change,
    [FAVORABLE]: m.favorable,
    [STATUS]: m.status,
  })),
);

// Plot: reads only data and the constants above
const formatValue = (d) => d3.format(",")(d[VALUE]);

// --- Grid geometry ------------------------------------------------------------
const metrics = Array.from(d3.group(data, (d) => d[METRIC]).values(), (r) => {
  const ordered = r.filter((d) => d[HISTORY] != null).sort((a, b) => a[PERIOD] - b[PERIOD]);
  return { ...r[0], [HISTORY]: ordered.map((d) => d[HISTORY]) };
});
const cols = Math.min(3, metrics.length);
const rows = Math.ceil(metrics.length / cols);
const outerMargin = { top: 112, right: 40, bottom: 40, left: 40 };
const gap = 24;
const gridW = width - outerMargin.left - outerMargin.right;
const gridH = height - outerMargin.top - outerMargin.bottom;
const tileW = (gridW - gap * (cols - 1)) / cols;
const tileH = (gridH - gap * (rows - 1)) / rows;

const accentW = 6;
const padLeft = 22;
const padRight = 22;
const padTop = 24;
const padBottom = 20;
const contentX = accentW + padLeft;
const contentW = tileW - contentX - padRight;

// --- SVG mount ----------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("dashboard-metrics-tiles · javascript · d3 · anyplot.ai");

// --- Status legend --------------------------------------------------------------
const legend = [
  { label: "Good", color: GOOD, symbol: STATUS_SYMBOL.good },
  { label: "Warning", color: WARNING, symbol: STATUS_SYMBOL.warning },
  { label: "Critical", color: CRITICAL, symbol: STATUS_SYMBOL.critical },
];
const legendItemW = 110;
const legendW = legend.length * legendItemW;
const legendG = svg
  .append("g")
  .attr("transform", `translate(${(width - legendW) / 2}, 84)`);
const legendItems = legendG
  .selectAll("g")
  .data(legend)
  .join("g")
  .attr("transform", (d, i) => `translate(${i * legendItemW}, 0)`);
legendItems
  .append("path")
  .attr("transform", "translate(6,0)")
  .attr("d", (d) => d3.symbol().type(d.symbol).size(110)())
  .attr("fill", (d) => d.color);
legendItems
  .append("text")
  .attr("x", 18)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d.label);

// --- Tiles ----------------------------------------------------------------------
const tiles = svg
  .selectAll("g.tile")
  .data(metrics)
  .join("g")
  .attr("class", "tile")
  .attr("transform", (d, i) => {
    const col = i % cols;
    const row = Math.floor(i / cols);
    const x = outerMargin.left + col * (tileW + gap);
    const y = outerMargin.top + row * (tileH + gap);
    return `translate(${x},${y})`;
  });

// The critical-status tile gets a tinted surface + stronger border so the eye
// lands there first — a deliberate visual-weight difference, not a size change
// (tile footprint stays identical, preserving the uniform grid).
tiles
  .append("rect")
  .attr("width", tileW)
  .attr("height", tileH)
  .attr("rx", 14)
  .attr("fill", (d) =>
    d[STATUS] === CRITICAL_STATUS
      ? d3.interpolateRgb(t.elevatedBg, CRITICAL)(0.06)
      : t.elevatedBg,
  )
  .attr("stroke", (d) => (d[STATUS] === CRITICAL_STATUS ? CRITICAL : t.grid))
  .attr("stroke-width", (d) => (d[STATUS] === CRITICAL_STATUS ? 2.5 : 1));

tiles
  .append("rect")
  .attr("x", 0)
  .attr("width", (d) => (d[STATUS] === CRITICAL_STATUS ? accentW + 4 : accentW))
  .attr("height", tileH)
  .attr("rx", 3)
  .attr("fill", (d) => (STATUS_COLOR[d[STATUS]] ?? t.inkSoft));

// Status icon — shape-coded (circle/triangle/square), redundant with the
// accent-bar color so status still reads for color-vision-deficient viewers (VQ-04).
const labelY = padTop + 18;
tiles
  .append("path")
  .attr("transform", (d) => `translate(${contentX + 7},${labelY - 6})`)
  .attr("d", (d) => d3.symbol().type((STATUS_SYMBOL[d[STATUS]] ?? d3.symbolCircle)).size(90)())
  .attr("fill", (d) => (STATUS_COLOR[d[STATUS]] ?? t.inkSoft));

// Metric label
tiles
  .append("text")
  .attr("x", contentX + 20)
  .attr("y", labelY)
  .attr("fill", t.inkSoft)
  .style("font-size", "19px")
  .text((d) => d[METRIC]);

// Change indicator — arrow direction from sign, color from favorability
const changeGroup = tiles
  .append("g")
  .attr("transform", `translate(0,${labelY})`);
changeGroup
  .append("text")
  .attr("x", tileW - padRight)
  .attr("y", 0)
  .attr("text-anchor", "end")
  .attr("fill", (d) => (d[FAVORABLE] ? GOOD : CRITICAL))
  .style("font-size", "22px")
  .style("font-weight", "700")
  .text(
    (d) =>
      `${d[CHANGE] >= 0 ? "▲" : "▼"} ${Math.abs(d[CHANGE]).toFixed(1)}%`,
  );

// Value display (big number + unit)
const valueBaseline = padTop + 18 + 74;
const valueText = tiles
  .append("text")
  .attr("x", contentX)
  .attr("y", valueBaseline)
  .attr("fill", t.ink)
  .style("font-weight", "700");
valueText
  .append("tspan")
  .style("font-size", "54px")
  .text((d) => formatValue(d));
valueText
  .append("tspan")
  .attr("dx", 8)
  .style("font-size", "22px")
  .style("font-weight", "500")
  .attr("fill", t.inkSoft)
  .text((d) => d[UNIT]);

// --- Sparklines -------------------------------------------------------------
const sparkTop = valueBaseline + 26;
const sparkBottom = tileH - padBottom;
const sparkH = sparkBottom - sparkTop;

tiles.each(function (d) {
  const tile = d3.select(this);
  const x = d3
    .scaleLinear()
    .domain([0, d[HISTORY].length - 1])
    .range([0, contentW]);
  const yMin = d3.min(d[HISTORY]);
  const yMax = d3.max(d[HISTORY]);
  const pad = (yMax - yMin) * 0.15 || 1;
  const y = d3
    .scaleLinear()
    .domain([yMin - pad, yMax + pad])
    .range([sparkH, 0]);
  const color = (STATUS_COLOR[d[STATUS]] ?? t.inkSoft);

  const area = d3
    .area()
    .x((v, i) => x(i))
    .y0(sparkH)
    .y1((v) => y(v))
    .curve(d3.curveMonotoneX);
  const line = d3
    .line()
    .x((v, i) => x(i))
    .y((v) => y(v))
    .curve(d3.curveMonotoneX);

  const spark = tile
    .append("g")
    .attr("transform", `translate(${contentX},${sparkTop})`);
  spark
    .append("path")
    .datum(d[HISTORY])
    .attr("d", area)
    .attr("fill", color)
    .attr("opacity", 0.15);
  spark
    .append("path")
    .datum(d[HISTORY])
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", color)
    .attr("stroke-width", 2.5);
  spark
    .append("circle")
    .attr("cx", x(d[HISTORY].length - 1))
    .attr("cy", y(d[HISTORY][d[HISTORY].length - 1]))
    .attr("r", 6.5)
    .attr("fill", color)
    .attr("stroke", t.elevatedBg)
    .attr("stroke-width", 2);
});
