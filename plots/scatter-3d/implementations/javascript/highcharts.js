// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: server-hall thermal sensors, three rack rows, color = deviation from setpoint
const AISLE = "Aisle position (m)"; // role: x
const HEIGHT = "Rack height (m)"; // role: y
const DEPTH = "Row depth (m)"; // role: z
const DEVIATION = "Δ Temp vs. 22°C setpoint (°C)"; // role: color

// Constants: view settings of the axonometric projection, not tied to the sample
const ISO_ANGLE = Math.PI / 6;
const HEIGHT_STRETCH = 4; // the height axis runs 4x longer than metres on the floor
const POINT_RADIUS = 8;

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed;
  return function lcg() {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}
const rand = makeLcg(42);
function gaussian() {
  const u1 = Math.max(rand(), 1e-6);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const ROWS = [
  { depth: 3.5, bias: -1.8 }, // row A, cold aisle side
  { depth: 10, bias: 1.4 }, // row B, hot aisle
  { depth: 16.5, bias: -0.6 }, // row C
];
const RACKS = 16;
const SENSOR_HEIGHTS = [0.3, 1.35, 2.4];
const data = ROWS.flatMap((row) =>
  Array.from({ length: RACKS }, (_, i) => (i + 0.5) * (40 / RACKS)).flatMap((aisle) =>
    SENSOR_HEIGHTS.map((height) => {
      const hotspot = row.depth === 10 ? 1.6 * Math.exp(-(((aisle - 22) / 8) ** 2)) : 0;
      const raw = row.bias + (height - 1.35) * 2.4 + hotspot + gaussian() * 0.5;
      const deviation = Math.round(Math.min(Math.max(raw, -4), 6) * 10) / 10;
      return { [AISLE]: aisle, [HEIGHT]: height, [DEPTH]: row.depth, [DEVIATION]: deviation };
    }),
  ),
);

// Plot: Highcharts core has no 3D module, so a classic axonometric transform
// turns plain scatter coordinates into a 3D view without a z-axis.
const rows = data.filter((d) => d[AISLE] != null && d[HEIGHT] != null && d[DEPTH] != null);
const niceStep = (max) => {
  const base = 10 ** Math.floor(Math.log10(max));
  return max / base < 2.5 ? base / 2 : base;
};
const extent = (key) => {
  const step = niceStep(Math.max(...rows.map((d) => d[key])));
  return { step, max: Math.ceil(Math.max(...rows.map((d) => d[key])) / step) * step };
};
const xAx = extent(AISLE);
const zAx = extent(DEPTH);
const yAx = extent(HEIGHT);
const ticksOf = (ax) => Array.from({ length: Math.round(ax.max / ax.step) + 1 }, (_, i) => +(i * ax.step).toFixed(6));

function project(x, y, z) {
  return {
    px: (x - z) * Math.cos(ISO_ANGLE),
    py: (x + z) * Math.sin(ISO_ANGLE) + y * HEIGHT_STRETCH,
  };
}
const gridLine = (a, b) => [project(...a), project(...b)].map((p) => [p.px, p.py]);

// Diverging marks ramp: cold blue, grey at 0, hot red; interpolated by hand
// because a plain scatter series does not take part in colorAxis coloring.
const devs = rows.map((d) => d[DEVIATION]).filter((v) => v != null);
const lo = Math.min(-2, Math.floor(Math.min(...devs) / 2) * 2);
const hi = Math.max(2, Math.ceil(Math.max(...devs) / 2) * 2);
const [HOT, GREY, COLD] = [t.divMarks[0][1], t.divMarks[1][1], t.divMarks[2][1]];
const stops = [
  [0, COLD],
  [-lo / (hi - lo), GREY],
  [1, HOT],
];
function divergingColor(value) {
  if (value == null) return GREY;
  return value < 0
    ? Highcharts.color(GREY).tweenTo(Highcharts.color(COLD), Math.min(value / lo, 1))
    : Highcharts.color(GREY).tweenTo(Highcharts.color(HOT), Math.min(value / hi, 1));
}

// Far points first, so near ones lie on top
const sensorPoints = rows
  .slice()
  .sort((a, b) => b[AISLE] + b[DEPTH] - (a[AISLE] + a[DEPTH]))
  .map((d) => {
    const { px, py } = project(d[AISLE], d[HEIGHT], d[DEPTH]);
    return {
      x: px,
      y: py,
      color: Highcharts.color(divergingColor(d[DEVIATION])).get(),
      origX: d[AISLE],
      origY: d[HEIGHT],
      origZ: d[DEPTH],
      colorValue: d[DEVIATION],
    };
  });
const dropLines = sensorPoints.flatMap((p) => [[p.x, p.y], [p.x, p.y - p.origY * HEIGHT_STRETCH], null]);

// Frame: floor grid, grids on the two far walls, a height axis at the left corner, numeric ticks
const xTicks = ticksOf(xAx);
const zTicks = ticksOf(zAx);
const yTicks = ticksOf(yAx);
const frameLines = [
  ...zTicks.map((z) => gridLine([0, 0, z], [xAx.max, 0, z])),
  ...xTicks.map((x) => gridLine([x, 0, 0], [x, 0, zAx.max])),
  // far wall at the largest depth
  ...xTicks.map((x) => gridLine([x, 0, zAx.max], [x, yAx.max, zAx.max])),
  ...yTicks.map((h) => gridLine([0, h, zAx.max], [xAx.max, h, zAx.max])),
  // far wall at the largest aisle position
  ...zTicks.map((z) => gridLine([xAx.max, 0, z], [xAx.max, yAx.max, z])),
  ...yTicks.map((h) => gridLine([xAx.max, h, 0], [xAx.max, h, zAx.max])),
];
const heightAxisLine = gridLine([0, 0, zAx.max], [0, yAx.max, zAx.max]);

const tickLabel = (p, text) => ({ x: p.px, y: p.py, name: String(text) });
const tickSeries = (name, points, labelOptions) => ({
  type: "scatter",
  name,
  data: points,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    allowOverlap: true,
    crop: false,
    overflow: "allow",
    format: "{point.name}",
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal", textOutline: "none" },
    ...labelOptions,
  },
});
const aisleTicks = xTicks.map((x) => tickLabel(project(x, 0, 0), x));
const depthTicks = zTicks.map((z) => tickLabel(project(0, 0, z), z));
const heightTicks = yTicks.map((h) => tickLabel(project(0, h, zAx.max), h));
const axisTitles = [
  { ...tickLabel(project(xAx.max / 2, 0, 0), `${AISLE} →`), dataLabels: { align: "left", x: 40, y: 8, verticalAlign: "top" } },
  { ...tickLabel(project(0, 0, zAx.max / 2), `← ${DEPTH}`), dataLabels: { align: "right", x: -40, y: 8, verticalAlign: "top" } },
  { ...tickLabel(project(0, yAx.max, zAx.max), `${HEIGHT}, stretched ${HEIGHT_STRETCH}×`), dataLabels: { align: "right", verticalAlign: "bottom", x: 30, y: -30 } },
];

// One scale on both screen axes: the axis ranges follow the plot area's pixel shape
const mount = document.getElementById("container");
const margin = { left: 60, right: 60, top: 100, bottom: 40 };
const pad = { left: 150, right: 120, bottom: 100 }; // pixels kept free for tick labels and titles
const plotW = mount.clientWidth - margin.left - margin.right;
const plotH = mount.clientHeight - margin.top - margin.bottom;
const corners = [
  project(0, 0, 0),
  project(xAx.max, yAx.max, 0),
  project(0, yAx.max, zAx.max),
  project(xAx.max, yAx.max, zAx.max),
];
const pxMin = Math.min(...corners.map((c) => c.px));
const pxMax = Math.max(...corners.map((c) => c.px));
const pyMin = Math.min(...corners.map((c) => c.py));
const pyMax = Math.max(...corners.map((c) => c.py));
const unitsPerPixel = Math.max((pxMax - pxMin) / (plotW - pad.left - pad.right), (pyMax - pyMin) / (plotH - pad.bottom - 20));
const xMin = (pxMin + pxMax) / 2 + ((pad.right - pad.left) * unitsPerPixel) / 2 - (plotW * unitsPerPixel) / 2;
const yMin = pyMin - pad.bottom * unitsPerPixel;

// Color bar: the core renderer draws it once the chart has laid out, reading
// the same stops that color the points.
const barTicks = Array.from({ length: (hi - lo) / 2 + 1 }, (_, i) => lo + i * 2);
const signed = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}°C`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginLeft: margin.left,
    marginRight: margin.right,
    marginTop: margin.top,
    marginBottom: margin.bottom,
    style: { fontFamily: "inherit" },
    events: {
      load: function onLoad() {
        const barWidth = 240;
        const barHeight = 14;
        const barX = this.chartWidth - barWidth - 70;
        const barY = 70;
        this.renderer.text(DEVIATION.replace(" (°C)", ""), barX, barY - 10).css({ color: t.inkSoft, fontSize: "14px" }).add();
        this.renderer
          .rect(barX, barY, barWidth, barHeight)
          .attr({
            fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops },
            stroke: t.inkSoft,
            "stroke-width": 1,
          })
          .add();
        barTicks.forEach((v, i) => {
          const tx = barX + (barWidth * i) / (barTicks.length - 1);
          this.renderer.path(["M", tx, barY + barHeight, "L", tx, barY + barHeight + 5]).attr({ stroke: t.inkSoft, "stroke-width": 1 }).add();
          this.renderer
            .text(signed(v), tx, barY + barHeight + 24)
            .attr({ align: "center" })
            .css({ color: t.inkSoft, fontSize: "14px" })
            .add();
        });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Data Center Thermal Sensors · scatter-3d · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { visible: false, min: xMin, max: xMin + plotW * unitsPerPixel, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, title: { text: null }, min: yMin, max: yMin + plotH * unitsPerPixel, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    pointFormat:
      `${AISLE}: {point.origX:.1f}<br/>${DEPTH}: {point.origZ:.1f}<br/>` +
      `${HEIGHT}: {point.origY:.1f}<br/>Δ Temp: {point.colorValue:.1f}°C`,
  },
  plotOptions: {
    series: {
      animation: false,
      cropThreshold: Infinity,
      turboThreshold: 0, // gaps (null) in the drop-line series stay legal at any row count
      // hovering a sensor changes nothing else on the chart
      states: { hover: { enabled: false }, inactive: { enabled: false } },
    },
  },
  series: [
    ...frameLines.map((line) => ({
      type: "line",
      data: line,
      color: t.grid,
      lineWidth: 1,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    })),
    {
      type: "line",
      data: dropLines,
      color: t.inkSoft,
      lineWidth: 0.75,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "line",
      data: heightAxisLine,
      color: t.inkSoft,
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    tickSeries("Aisle ticks", aisleTicks, { align: "left", x: 8, verticalAlign: "top", y: 6 }),
    tickSeries("Depth ticks", depthTicks, { align: "right", x: -8, verticalAlign: "top", y: 10 }),
    tickSeries("Height ticks", heightTicks, { align: "right", x: -8 }),
    tickSeries("Axis titles", axisTitles, { style: { color: t.inkSoft, fontSize: "16px", fontWeight: "normal", textOutline: "none" } }),
    {
      type: "scatter",
      name: "Sensors",
      data: sensorPoints,
      showInLegend: false,
      // Explicit circle symbol avoids Highcharts' per-series symbol cycling;
      // the ink-soft outline keeps near-zero deviations visible on either page.
      marker: { symbol: "circle", radius: POINT_RADIUS, lineColor: t.inkSoft, lineWidth: 1, states: { hover: { enabled: false } } },
    },
  ],
});
