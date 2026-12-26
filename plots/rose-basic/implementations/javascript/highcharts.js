// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so there is
// no polar or variable-radius series. Each month is its own core pie series,
// sized to the month's radius, whose single visible slice is the 30-degree
// wedge (the other eleven slices are hidden but keep their angle), so segment
// length, not area, encodes the data and the library draws and tooltips it.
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

const TITLE = "rose-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.round(22 * Math.min(1, 67 / TITLE.length)) + "px";

// --- Chart ---------------------------------------------------------------
const outerPx = 0.4 * 1200; // the last ring spans 80% of the mount width
const START_ANGLE = -180 / MONTHS.length; // Jan centered at the top, clockwise
const slices = (i) => MONTHS.map((m, k) => ({ name: m, y: 1, visible: k === i, custom: { value: VALUES[k] } }));
const pieBase = {
  type: "pie",
  center: ["50%", "50%"],
  startAngle: START_ANGLE,
  ignoreHiddenPoint: false,
  slicedOffset: 0,
  animation: false,
  showInLegend: false,
  enableMouseTracking: true,
  dataLabels: { enabled: false },
  states: { inactive: { opacity: 1 }, hover: { brightness: 0.08, halo: null } },
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [120, 40, 50, 40],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },
  subtitle: {
    text: `${YIELD.split(" (")[0]} of one roof by ${MONTH.toLowerCase()} (${UNIT})`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "16px" },
    formatter() {
      return `<b>${this.point.name}: ${this.point.custom.value} ${UNIT}</b>`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    // Month names: an even pie of invisible slices whose outside labels sit at each wedge's bearing
    {
      ...pieBase,
      name: MONTH,
      size: 2 * outerPx,
      enableMouseTracking: false,
      zIndex: 1,
      borderWidth: 0,
      colors: MONTHS.map(() => "transparent"),
      data: MONTHS.map((m) => ({ name: m, y: 1 })),
      dataLabels: {
        enabled: true,
        distance: 14,
        connectorWidth: 0,
        format: "{point.name}",
        style: { color: t.ink, fontSize: "18px", fontWeight: "600", textOutline: "none" },
      },
    },
    // One pie per month; its diameter is twice the wedge radius (zero draws nothing)
    ...MONTHS.map((m, i) => ({
      ...pieBase,
      name: m,
      size: Math.max(0, 2 * outerPx * (VALUES[i] / MAX_VALUE)),
      zIndex: 2,
      colors: [t.palette[0]],
      colorByPoint: false,
      color: t.palette[0],
      borderColor: t.pageBg,
      borderWidth: 2,
      data: slices(i),
    })),
  ],
});

// --- Radial grid rings and their numbers (chrome) ------------------------------
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const scaleAngle = -Math.PI / 2 - SLICE_ANGLE / 2; // Dec/Jan boundary, the shortest wedges
RING_LEVELS.forEach((level) => {
  const r = outerPx * (level / MAX_VALUE);
  chart.renderer.circle(cx, cy, r).attr({ stroke: t.grid, "stroke-width": 1, fill: "none", zIndex: 1 }).add();
  chart.renderer
    .text(String(level), cx + r * Math.cos(scaleAngle), cy + r * Math.sin(scaleAngle) + 5, false)
    .attr({ align: "center", zIndex: 3 })
    .css({ color: t.inkSoft, fontSize: "15px", textOutline: `4px ${t.pageBg}` })
    .add();
});
