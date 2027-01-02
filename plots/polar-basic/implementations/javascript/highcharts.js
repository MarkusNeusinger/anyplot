// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so the
// native polar chart type isn't available. Each (hour, visits) polar
// coordinate is projected to Cartesian axes of a fixed pixel-like extent, and
// every element (rings, spokes, the closed data line with its markers, the
// radial scale and the hour labels) is a real Highcharts line/scatter series.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of day"; // role: theta
const VISITS = "Visits"; // role: radius

// Data
const data = [
  850, 620, 480, 390, 350, 420, 680, 1200, 1900, 2400, 2650, 2800, 2900, 2950,
  2850, 2700, 2600, 2750, 3100, 3600, 3950, 3700, 2900, 1800,
].map((visits, hour) => ({ [HOUR]: hour, [VISITS]: visits }));

// Plot: average website visits by hour of day
// Radial scale: rings every 1,000 visits up to the first ring above the maximum
const RING_STEP = 1000;
const MAX_VALUE = Math.ceil(Math.max(...data.map((d) => d[VISITS])) / RING_STEP) * RING_STEP;
const RING_LEVELS = Array.from({ length: MAX_VALUE / RING_STEP }, (_, i) => (i + 1) * RING_STEP);
// Eight angular labels around the circle, at regular intervals
const SPOKE_EVERY = data.length / 8;
const spokeRows = data.filter((_, i) => i % SPOKE_EVERY === 0);

const hourName = (hour) => `${hour % 12 === 0 ? 12 : hour % 12} ${hour < 12 ? "AM" : "PM"}`;
const formatHour = (hour) => hourName(hour).replace(" ", ":00 ");

const TITLE = "polar-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.round(22 * Math.min(1, 67 / TITLE.length)) + "px";

// --- Geometry: axes span the plot area in CSS px, so 1 axis unit = 1 px -------
const MARGIN = [90, 50, 50, 50]; // top, right, bottom, left
const plotW = window.ANYPLOT_SIZE.width - MARGIN[1] - MARGIN[3];
const plotH = window.ANYPLOT_SIZE.height - MARGIN[0] - MARGIN[2];
const cx = plotW / 2;
const cy = plotH / 2;
const outerR = Math.min(plotW, plotH) / 2 - 62;

// hour 0 points straight up (midnight); hours proceed clockwise like a clock face
// (axis y grows upward, so the sine term is negated)
const angleOf = (hour) => Math.PI / 2 - (hour / data.length) * (2 * Math.PI);
const pointAt = (hour, radiusFrac) => [
  cx + outerR * radiusFrac * Math.cos(angleOf(hour)),
  cy + outerR * radiusFrac * Math.sin(angleOf(hour)),
];

const quiet = { enableMouseTracking: false, marker: { enabled: false }, animation: false, cropThreshold: Infinity };

// Radial grid rings: one closed line series per ring level
const ringSeries = RING_LEVELS.map((level) => ({
  ...quiet,
  type: "line",
  name: `${level.toLocaleString()} ${VISITS}`,
  color: t.grid,
  lineWidth: 1,
  zIndex: 1,
  data: Array.from({ length: 121 }, (_, i) => pointAt((i / 120) * data.length, level / MAX_VALUE)),
}));

// Angular spokes: one segment per labelled hour, in the grid color so they recede
const spokeSeries = spokeRows.map((d) => ({
  ...quiet,
  type: "line",
  name: hourName(d[HOUR]),
  color: t.grid,
  lineWidth: 1,
  zIndex: 1,
  data: [[cx, cy], pointAt(d[HOUR], 1)],
}));

// Data curve: closed loop, hour 23 wraps back to hour 0
const vertices = [...data, data[0]].map((d, i) => ({
  x: pointAt(i, d[VISITS] / MAX_VALUE)[0],
  y: pointAt(i, d[VISITS] / MAX_VALUE)[1],
  name: formatHour(d[HOUR]),
  custom: { actualValue: d[VISITS] },
}));

// Radial scale: ring numbers stand on their rings midway between 12 AM and 3 AM,
// each on a page-colored backing so no ring line runs through the text; the
// outermost one carries the italic "Visits" unit after its number
const LABEL_HOUR = SPOKE_EVERY / 2;
const ringLabelData = RING_LEVELS.map((level, i) => {
  const [x, y] = pointAt(LABEL_HOUR, level / MAX_VALUE);
  const isLast = i === RING_LEVELS.length - 1;
  return {
    x,
    y,
    dataLabels: {
      format: level.toLocaleString() + (isLast ? ` <i>${VISITS}</i>` : ""),
      align: "center",
      verticalAlign: "middle",
      x: 0,
      y: 0,
    },
  };
});

// Hour labels just outside the outer ring
const hourLabelData = spokeRows.map((d) => {
  const angle = angleOf(d[HOUR]);
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const [x, y] = pointAt(d[HOUR], 1 + 34 / outerR);
  const align = cos > 0.3 ? "left" : cos < -0.3 ? "right" : "center";
  return { x, y, dataLabels: { format: hourName(d[HOUR]), align, verticalAlign: "middle", y: -sin * 6 + 5 } };
});

const axisBase = { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: MARGIN,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },
  subtitle: {
    text: "Average hourly visits over a 24-hour cycle",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { ...axisBase, min: 0, max: plotW },
  yAxis: { ...axisBase, min: 0, max: plotH },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.point.name}</b><br/>${this.point.custom.actualValue.toLocaleString()} visits`;
    },
  },
  plotOptions: { series: { animation: false, states: { inactive: { enabled: false } } } },
  series: [
    ...ringSeries,
    ...spokeSeries,
    {
      type: "line",
      name: VISITS,
      color: t.palette[0],
      lineWidth: 3,
      zIndex: 3,
      cropThreshold: Infinity,
      stickyTracking: false,
      // The closed curve runs back in x, so the nearest point is searched in x and y
      findNearestPointBy: "xy",
      linecap: "round",
      marker: {
        enabled: true,
        symbol: "circle",
        radius: 5,
        fillColor: t.palette[0],
        lineColor: t.palette[0],
        lineWidth: 0,
        states: { hover: { enabled: true, radius: 6 } },
      },
      data: vertices,
    },
    {
      ...quiet,
      type: "scatter",
      name: "Radial scale",
      zIndex: 4,
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "allow",
        backgroundColor: t.pageBg,
        padding: 4,
        borderRadius: 4,
        style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
      },
      data: ringLabelData,
    },
    {
      ...quiet,
      type: "scatter",
      name: HOUR,
      zIndex: 4,
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "allow",
        style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" },
      },
      data: hourLabelData,
    },
  ],
});
