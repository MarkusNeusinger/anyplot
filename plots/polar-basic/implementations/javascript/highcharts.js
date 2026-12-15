// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-07-25
//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so the
// native polar chart type isn't available. We project each (hour, visits)
// polar coordinate to Cartesian ourselves. The grid rings, spokes, and the
// translucent data area still need the core SVG renderer (there is no
// native equivalent without highcharts-more), but the data markers, the
// radial-scale numbers, and the hour labels are all real Highcharts series
// bound to the projected coordinates — native marker/dataLabels APIs
// instead of renderer text/circles — same polar-projection technique the
// radar-basic implementation uses, with more of the chrome on real APIs.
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

// --- Chart (empty core chart used as a canvas for the renderer overlay) ----
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [150, 90, 90, 90],
  },
  credits: { enabled: false },
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: titleFs, fontWeight: "600" },
  },
  subtitle: {
    text: "Average hourly visits over a 24-hour cycle",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  yAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0, startOnTick: false, endOnTick: false, minPadding: 0, maxPadding: 0 },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      return `<b>${this.point.name}</b><br/>${this.point.custom.actualValue.toLocaleString()} visits`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Fix the (visible: false) axes to a known pixel-space extent so real series
// can be data-bound at the same polar-projected coordinates the renderer
// overlay uses below — this keeps the PNG output stable while giving the
// interactive HTML genuine Highcharts series/tooltip/dataLabels usage.
chart.xAxis[0].setExtremes(0, chart.plotWidth, false);
chart.yAxis[0].setExtremes(0, chart.plotHeight, false);

// --- Geometry ----------------------------------------------------------------
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const outerR = Math.min(chart.plotWidth, chart.plotHeight) / 2 - 70;

// hour 0 points straight up (midnight); hours proceed clockwise like a clock face
const angleOf = (hour) => -Math.PI / 2 + (hour / data.length) * (2 * Math.PI);
const pointAt = (hour, radiusFrac) => {
  const angle = angleOf(hour);
  return [cx + outerR * radiusFrac * Math.cos(angle), cy + outerR * radiusFrac * Math.sin(angle)];
};
// project a renderer-space [x, y] pixel into the fixed-extent axis coordinates
// the data-bound series below use (yAxis increases upward, so flip y).
const toAxisXY = ([sx, sy]) => [sx - chart.plotLeft, chart.plotTop + chart.plotHeight - sy];

// --- Radial grid rings (no native polar axis without highcharts-more) ----------
RING_LEVELS.forEach((level) => {
  chart.renderer
    .circle(cx, cy, outerR * (level / MAX_VALUE))
    .attr({ stroke: t.grid, "stroke-width": 1, fill: "none", zIndex: 1 })
    .add();
});

// --- Angular spokes (geometry only; hour labels below are a real series) -------
spokeRows.forEach((d) => {
  const [ox, oy] = pointAt(d[HOUR], 1);
  chart.renderer
    .path(["M", cx, cy, "L", ox, oy])
    .attr({ stroke: t.inkSoft, "stroke-width": 1, zIndex: 1 })
    .add();
});

// --- Data curve (closed loop — hour 23 wraps back to hour 0) -------------------
const vertices = data.map((d) => pointAt(d[HOUR], d[VISITS] / MAX_VALUE));
const path = ["M"];
vertices.forEach(([x, y], i) => path.push(...(i === 0 ? [x, y] : ["L", x, y])));
path.push("Z");

chart.renderer
  .path(path)
  .attr({
    fill: t.palette[0],
    "fill-opacity": 0.2,
    stroke: t.palette[0],
    "stroke-width": 3,
    "stroke-linejoin": "round",
    zIndex: 2,
  })
  .add();

// --- Real Highcharts series ---------------------------------------------------
// 1) Hourly visits: native scatter markers at the projected vertices (replaces
//    a manual renderer-circle loop); hover shows hour and visits.
const hourlyData = data.map((d, i) => {
  const [ax, ay] = toAxisXY(vertices[i]);
  return {
    x: ax,
    y: ay,
    name: formatHour(d[HOUR]),
    custom: { actualValue: d[VISITS] },
  };
});

chart.addSeries(
  {
    type: "scatter",
    name: "Hourly visits",
    zIndex: 1,
    color: t.palette[0],
    enableMouseTracking: true,
    stickyTracking: false,
    animation: false,
    marker: {
      enabled: true,
      radius: 5,
      fillColor: t.palette[0],
      lineColor: t.pageBg,
      lineWidth: 1.5,
      states: { hover: { enabled: true, radius: 6, lineWidth: 1.5, lineColor: t.pageBg } },
    },
    dataLabels: { enabled: false, crop: false, overflow: "allow" },
    data: hourlyData,
  },
  false
);

// 2) Radial scale: the ring numbers plus one explicit "Visits" unit label
//    (VQ-06), rendered via dataLabels bound to real (invisible-marker) points
//    instead of chart.renderer.text.
const ringLabelData = RING_LEVELS.map((level) => {
  const [ax, ay] = toAxisXY(pointAt(0, level / MAX_VALUE));
  return {
    x: ax,
    y: ay,
    dataLabels: { format: level.toLocaleString(), align: "left", verticalAlign: "middle", x: 8, y: 4 },
  };
});
const [unitAx, unitAy] = toAxisXY(pointAt(0, RING_LEVELS[RING_LEVELS.length - 1] / MAX_VALUE));
ringLabelData.push({
  x: unitAx,
  y: unitAy,
  dataLabels: {
    format: VISITS,
    align: "left",
    verticalAlign: "middle",
    x: 54,
    y: 4,
    style: { color: t.inkSoft, fontSize: "11px", fontStyle: "italic", fontWeight: "400", textOutline: "none" },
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
      style: { color: t.inkSoft, fontSize: "12px", fontWeight: "400", textOutline: "none" },
    },
    data: ringLabelData,
  },
  false
);

// 3) Hour of day: the 8 compass-style hour labels, again via dataLabels bound
//    to real points instead of chart.renderer.text.
const hourLabelData = spokeRows.map((d) => {
  const hour = d[HOUR];
  const angle = angleOf(hour);
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const [ax, ay] = toAxisXY(pointAt(hour, 1 + 36 / outerR));
  const align = cos > 0.3 ? "left" : cos < -0.3 ? "right" : "center";
  return {
    x: ax,
    y: ay,
    dataLabels: { format: hourName(hour), align, verticalAlign: "middle", y: sin * 6 + 5 },
  };
});

chart.addSeries(
  {
    type: "scatter",
    name: HOUR,
    zIndex: 3,
    enableMouseTracking: false,
    animation: false,
    marker: { enabled: false },
    dataLabels: {
      enabled: true,
      crop: false,
      overflow: "allow",
      style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" },
    },
    data: hourLabelData,
  },
  false
);

chart.redraw();
