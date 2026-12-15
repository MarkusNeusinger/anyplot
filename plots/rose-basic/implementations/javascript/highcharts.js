// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so the
// native polar chart type isn't available. Each compass wedge is drawn with
// the SVG renderer's own `arc()` primitive (the same primitive Highcharts
// pie slices use internally), with radius scaled linearly to value so
// segment length — not area — encodes the data, per the spec. A real
// invisible-marker scatter point sits at each wedge tip so hover still
// produces a genuine Highcharts tooltip instead of a static image.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: category
const HOURS = "Hours per year"; // role: value
const UNIT = "hrs/yr";

// Data: replace this block with your own records, one object per row
const data = [
  { [DIRECTION]: "N", [HOURS]: 620 },
  { [DIRECTION]: "NE", [HOURS]: 410 },
  { [DIRECTION]: "E", [HOURS]: 380 },
  { [DIRECTION]: "SE", [HOURS]: 290 },
  { [DIRECTION]: "S", [HOURS]: 340 },
  { [DIRECTION]: "SW", [HOURS]: 580 },
  { [DIRECTION]: "W", [HOURS]: 710 },
  { [DIRECTION]: "NW", [HOURS]: 520 },
];

// Plot: reads only data and the constants above
const DIRECTIONS = data.map((d) => d[DIRECTION]);
const FREQUENCY_HOURS = data.map((d) => d[HOURS]);
const MAX_VALUE = Math.ceil(Math.max(...FREQUENCY_HOURS.filter((v) => v != null)) / 200) * 200;
const RING_LEVELS = [1, 2, 3, 4].map((k) => (MAX_VALUE * k) / 4);
const SLICE_ANGLE = (2 * Math.PI) / DIRECTIONS.length;
const WEDGE_GAP = 0.025; // radians of empty space on each side of a wedge

const TITLE = "rose-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.round(22 * Math.min(1, 67 / TITLE.length)) + "px";

// --- Chart (empty core chart used as a canvas for the renderer overlay) ----
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [130, 90, 70, 90],
  },
  credits: { enabled: false },
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },
  subtitle: {
    text: `${HOURS} by ${DIRECTION.toLowerCase()}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  yAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.point.name}</b><br/>${this.point.custom.hours} ${UNIT}`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Fix the (visible: false) axes to a known pixel-space extent so the tooltip
// marker series below can be data-bound at the same projected coordinates
// the renderer overlay uses — keeps the PNG stable while giving the
// interactive HTML a genuine Highcharts series/tooltip.
chart.xAxis[0].setExtremes(0, chart.plotWidth, false);
chart.yAxis[0].setExtremes(0, chart.plotHeight, false);

// --- Geometry ----------------------------------------------------------------
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const outerR = Math.min(chart.plotWidth, chart.plotHeight) / 2 - 60;

// index 0 (N) points straight up; direction proceeds clockwise like a compass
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

// --- Angular spokes (one per compass direction) ------------------------------
DIRECTIONS.forEach((_, i) => {
  const [ox, oy] = pointAt(centerAngleOf(i), 1);
  chart.renderer
    .path(["M", cx, cy, "L", ox, oy])
    .attr({ stroke: t.grid, "stroke-width": 1, zIndex: 1 })
    .add();
});

// --- Wedges (radius proportional to value, not area) -------------------------
DIRECTIONS.forEach((direction, i) => {
  const center = centerAngleOf(i);
  const radius = outerR * (FREQUENCY_HOURS[i] / MAX_VALUE);
  chart.renderer
    .arc(cx, cy, radius, 0, center - SLICE_ANGLE / 2 + WEDGE_GAP, center + SLICE_ANGLE / 2 - WEDGE_GAP)
    .attr({ fill: t.palette[i % t.palette.length], stroke: t.pageBg, "stroke-width": 2, zIndex: 2 })
    .add();
});

// --- Real Highcharts series ---------------------------------------------------
// 1) Wedge-tip markers: real data points bound at each wedge's outer radius,
//    giving a genuine hover tooltip (category + value) over the static shape.
const wedgeData = DIRECTIONS.map((direction, i) => {
  const angle = centerAngleOf(i);
  const [ax, ay] = toAxisXY(pointAt(angle, FREQUENCY_HOURS[i] / MAX_VALUE));
  return { x: ax, y: ay, name: direction, custom: { hours: FREQUENCY_HOURS[i] } };
});

chart.addSeries(
  {
    type: "scatter",
    name: "Wind frequency",
    zIndex: 3,
    enableMouseTracking: true,
    stickyTracking: false,
    animation: false,
    marker: {
      enabled: true,
      radius: 5,
      lineWidth: 1.5,
      lineColor: t.pageBg,
    },
    colors: t.palette,
    colorByPoint: true,
    dataLabels: { enabled: false },
    data: wedgeData,
  },
  false
);

// 2) Compass labels: the 8 direction letters just outside the outermost ring.
const directionLabelData = DIRECTIONS.map((direction, i) => {
  const [ax, ay] = toAxisXY(pointAt(centerAngleOf(i), 1 + 34 / outerR));
  return { x: ax, y: ay, dataLabels: { format: direction, align: "center", verticalAlign: "middle" } };
});

chart.addSeries(
  {
    type: "scatter",
    name: "Compass direction",
    zIndex: 4,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    dataLabels: {
      enabled: true,
      crop: false,
      overflow: "allow",
      style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" },
    },
    data: directionLabelData,
  },
  false
);

// 3) Radial scale: the ring numbers plus one explicit unit label (VQ-06),
//    placed along a spoke-free bearing so they don't collide with a letter.
//    The bearing is the wedge boundary whose two neighbours are shortest, so
//    the labels clear the wedge fills as far out as possible.
const boundaryReach = FREQUENCY_HOURS.map((v, i) => Math.max(v, FREQUENCY_HOURS[(i + 1) % FREQUENCY_HOURS.length]));
const scaleAngle = centerAngleOf(boundaryReach.indexOf(Math.min(...boundaryReach))) + SLICE_ANGLE / 2;
const ringLabelData = RING_LEVELS.map((level) => {
  const [ax, ay] = toAxisXY(pointAt(scaleAngle, level / MAX_VALUE));
  return { x: ax, y: ay, dataLabels: { format: String(level), align: "left", verticalAlign: "middle", x: 6, y: -4 } };
});
const [unitAx, unitAy] = toAxisXY(pointAt(scaleAngle, RING_LEVELS[RING_LEVELS.length - 1] / MAX_VALUE));
ringLabelData.push({
  x: unitAx,
  y: unitAy,
  dataLabels: {
    format: UNIT,
    align: "left",
    verticalAlign: "middle",
    x: 52,
    y: -4,
    style: { color: t.inkSoft, fontSize: "13px", fontStyle: "italic", fontWeight: "400", textOutline: `3px ${t.pageBg}` },
  },
});

chart.addSeries(
  {
    type: "scatter",
    name: "Radial scale",
    zIndex: 2,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    dataLabels: {
      enabled: true,
      crop: false,
      overflow: "allow",
      style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: `3px ${t.pageBg}` },
    },
    data: ringLabelData,
  },
  false
);

chart.redraw();
