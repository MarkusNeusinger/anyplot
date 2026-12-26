// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so the
// native polar chart type isn't available. Each month wedge is drawn with
// the SVG renderer's own `arc()` primitive (the same primitive Highcharts
// pie slices use internally), with radius scaled linearly to value so
// segment length — not area — encodes the data, per the spec. Hovering a
// wedge hands a real Highcharts point to the library's own tooltip.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const YIELD = "Solar yield (kWh)"; // role: value
const UNIT = "kWh";
const RING_STEP = 100; // distance between the faint value rings

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "Jan", [YIELD]: 62 },
  { [MONTH]: "Feb", [YIELD]: 118 },
  { [MONTH]: "Mar", [YIELD]: 290 },
  { [MONTH]: "Apr", [YIELD]: 440 },
  { [MONTH]: "May", [YIELD]: 570 },
  { [MONTH]: "Jun", [YIELD]: 640 },
  { [MONTH]: "Jul", [YIELD]: 625 },
  { [MONTH]: "Aug", [YIELD]: 520 },
  { [MONTH]: "Sep", [YIELD]: 355 },
  { [MONTH]: "Oct", [YIELD]: 190 },
  { [MONTH]: "Nov", [YIELD]: 80 },
  { [MONTH]: "Dec", [YIELD]: 45 },
];

// Plot: reads only data and the constants above
const MONTHS = data.map((d) => d[MONTH]);
const VALUES = data.map((d) => d[YIELD]);
const MAX_VALUE = Math.ceil(Math.max(...VALUES.filter((v) => v != null)) / RING_STEP) * RING_STEP;
const RING_LEVELS = Array.from({ length: MAX_VALUE / RING_STEP }, (_, k) => (k + 1) * RING_STEP);
const SLICE_ANGLE = (2 * Math.PI) / MONTHS.length;
const WEDGE_GAP = 0.012; // radians of empty space on each side of a wedge

const TITLE = "rose-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.round(22 * Math.min(1, 67 / TITLE.length)) + "px";

// --- Chart (empty core chart used as a canvas for the renderer overlay) ----
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [120, 40, 50, 40],
  },
  credits: { enabled: false },
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },
  subtitle: {
    text: `${YIELD.split(" (")[0]} of one roof by ${MONTH.toLowerCase()} (${UNIT})`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  xAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  yAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "16px" },
    formatter() {
      return `<b>${this.point.name}: ${this.point.custom.value} ${UNIT}</b>`;
    },
  },
  plotOptions: { series: { animation: false, states: { inactive: { opacity: 1 } } } },
  series: [],
});

// Fix the (visible: false) axes to a known pixel-space extent so the tooltip
// series below can be data-bound at the same projected coordinates the
// renderer overlay uses.
chart.xAxis[0].setExtremes(0, chart.plotWidth, false);
chart.yAxis[0].setExtremes(0, chart.plotHeight, false);

// --- Geometry ----------------------------------------------------------------
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const outerR = 0.4 * chart.chartWidth; // the last ring spans 80% of the canvas width

// index 0 (January) is centered at the top; months proceed clockwise
const centerAngleOf = (i) => -Math.PI / 2 + i * SLICE_ANGLE;
const pointAt = (angle, radiusFrac) => [cx + outerR * radiusFrac * Math.cos(angle), cy + outerR * radiusFrac * Math.sin(angle)];
const toAxisXY = ([sx, sy]) => [sx - chart.plotLeft, chart.plotTop + chart.plotHeight - sy];

// --- Radial grid rings -------------------------------------------------------
RING_LEVELS.forEach((level) => {
  chart.renderer
    .circle(cx, cy, outerR * (level / MAX_VALUE))
    .attr({ stroke: t.grid, "stroke-width": 1, fill: "none", zIndex: 1 })
    .add();
});

// --- Tooltip anchors: one invisible real point per month, mid-wedge ----------
const anchorData = MONTHS.map((month, i) => {
  const [ax, ay] = toAxisXY(pointAt(centerAngleOf(i), VALUES[i] / MAX_VALUE / 2));
  return { x: ax, y: ay, name: month, custom: { value: VALUES[i] } };
});
chart.addSeries(
  {
    type: "scatter",
    name: YIELD,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    data: anchorData,
  },
  false
);
chart.redraw();
const anchors = chart.series[0].points;

// --- Wedges (radius proportional to value, not area) -------------------------
// A zero value draws no wedge, which leaves its sector empty.
MONTHS.forEach((_, i) => {
  if (!(VALUES[i] > 0)) return;
  const center = centerAngleOf(i);
  const radius = outerR * (VALUES[i] / MAX_VALUE);
  chart.renderer
    .arc(cx, cy, radius, 0, center - SLICE_ANGLE / 2 + WEDGE_GAP, center + SLICE_ANGLE / 2 - WEDGE_GAP)
    .attr({ fill: t.palette[0], stroke: t.pageBg, "stroke-width": 2, zIndex: 2 })
    .on("mouseover", () => chart.tooltip.refresh(anchors[i]))
    .on("mouseout", () => chart.tooltip.hide(0))
    .add();
});

// --- Labels: month names outside the outer ring, plain ring numbers ----------
// The ring numbers sit on the boundary between December and January, where the
// wedges are shortest, so every number stands beside the wedges on open page.
const scaleAngle = centerAngleOf(0) - SLICE_ANGLE / 2;
const monthLabelData = MONTHS.map((month, i) => {
  const [ax, ay] = toAxisXY(pointAt(centerAngleOf(i), 1 + 34 / outerR));
  return { x: ax, y: ay, dataLabels: { format: month, align: "center", verticalAlign: "middle" } };
});
chart.addSeries(
  {
    type: "scatter",
    name: MONTH,
    zIndex: 4,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    dataLabels: {
      enabled: true,
      crop: false,
      overflow: "allow",
      style: { color: t.ink, fontSize: "18px", fontWeight: "600", textOutline: "none" },
    },
    data: monthLabelData,
  },
  false
);

const ringLabelData = RING_LEVELS.map((level) => {
  const [ax, ay] = toAxisXY(pointAt(scaleAngle, level / MAX_VALUE));
  return { x: ax, y: ay, dataLabels: { format: String(level), align: "center", verticalAlign: "middle" } };
});
chart.addSeries(
  {
    type: "scatter",
    name: "Radial scale",
    zIndex: 3,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    dataLabels: {
      enabled: true,
      crop: false,
      overflow: "allow",
      style: { color: t.inkSoft, fontSize: "15px", fontWeight: "400", textOutline: `4px ${t.pageBg}` },
    },
    data: ringLabelData,
  },
  false
);

chart.redraw();
