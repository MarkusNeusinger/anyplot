// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-10

const t = window.ANYPLOT_TOKENS;

// Constants
const ISO_ANGLE = Math.PI / 6; // axonometric view angle
const VERTICAL_EXAGGERATION = 9; // exaggerate height so the y-axis reads clearly
const POINT_ALPHA = 0.82; // translucent markers so overlapping sensors stay legible
const SETPOINT_C = 22; // cooling setpoint the color variable is measured against

// Columns: set these to your data's column names
const X = "Aisle position (m)"; // role: x
const Y = "Rack height (m)"; // role: y
const Z = "Row depth (m)"; // role: z
const COLOR = "Temperature deviation (°C)"; // role: color

// Data: replace this block with your own records, one object per row
// Server-hall thermal sensors in three rack rows; color is the deviation
// from the cooling setpoint, the fourth, continuous variable of the spec.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-6))) * Math.cos(2 * Math.PI * rand());
  const clusters = [
    { x: 8, z: 6, bias: -0.6, n: 46 }, // Row A
    { x: 24, z: 14, bias: 2.6, n: 50 }, // Row B, hot aisle
    { x: 34, z: 4, bias: 0.4, n: 44 }, // Row C
  ];
  const rows = [];
  clusters.forEach((c) => {
    for (let i = 0; i < c.n; i += 1) {
      const x = Math.min(Math.max(c.x + gaussian() * 3.2, 0), 42);
      const z = Math.min(Math.max(c.z + gaussian() * 3.2, 0), 20);
      const y = 0.3 + rand() * 2.4;
      rows.push({ [X]: x, [Y]: y, [Z]: z, [COLOR]: c.bias + (y - 1.5) * 1.15 + gaussian() * 0.7 });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[X] != null && d[Y] != null && d[Z] != null && d[COLOR] != null);
const maxOf = (key) => Math.max(...valid.map((d) => d[key]));
const xMax = Math.ceil(maxOf(X));
const yMax = Math.ceil(maxOf(Y));
const zMax = Math.ceil(maxOf(Z));
const colorRange = Math.ceil(Math.max(...valid.map((d) => Math.abs(d[COLOR]))));

// Highcharts core has no 3D module, so a classic axonometric transform turns
// the x/y/z columns into plain scatter coordinates.
function project(x, y, z) {
  return {
    px: (x - z) * Math.cos(ISO_ANGLE),
    py: (x + z) * Math.sin(ISO_ANGLE) + y * VERTICAL_EXAGGERATION,
  };
}

// Plain scatter has no colorAxis, so the diverging ramp's stops are interpolated by hand.
function divergingColor(value) {
  const frac = Math.min(Math.max((value + colorRange) / (2 * colorRange), 0), 1);
  const stops = t.divMarks;
  const hi = Math.max(stops.findIndex(([pos]) => pos >= frac), 1);
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  const k = (frac - p0) / (p1 - p0);
  const rgb = [1, 3, 5].map((i) => {
    const a = parseInt(c0.slice(i, i + 2), 16);
    const b = parseInt(c1.slice(i, i + 2), 16);
    return Math.round(a + (b - a) * k);
  });
  return `rgba(${rgb.join(",")},${POINT_ALPHA})`;
}

const sensorPoints = valid.map((d) => {
  const { px, py } = project(d[X], d[Y], d[Z]);
  return {
    x: px,
    y: py,
    color: divergingColor(d[COLOR]),
    origX: d[X],
    origY: d[Y],
    origZ: d[Z],
    colorValue: d[COLOR],
    marker: { radius: 10 - (d[Z] / zMax) * 5 }, // farther rows sit smaller: a depth cue
  };
});

// Reference wireframe: floor grid and the height axis with numeric ticks
const gridLine = (a, b) => [project(...a), project(...b)].map((p) => [p.px, p.py]);
const floorLines = [];
for (let i = 0; i <= 4; i += 1) {
  floorLines.push(gridLine([0, 0, (zMax * i) / 4], [xMax, 0, (zMax * i) / 4]));
  floorLines.push(gridLine([(xMax * i) / 4, 0, 0], [(xMax * i) / 4, 0, zMax]));
}
const heightAxisLine = gridLine([0, 0, zMax], [0, yMax, zMax]);
const heightTicks = [0, yMax / 2, yMax];
const heightTickLines = heightTicks.map((h) => gridLine([-0.9, h, zMax], [0.9, h, zMax]));
const heightTickLabels = heightTicks.map((h) => {
  const p = project(-3.2, h, zMax);
  return { x: p.px, y: p.py, name: `${h}m` };
});
const axisLabelPoints = [
  { p: project(xMax, 0, 0), text: `${X} →` },
  { p: project(-3, 0, zMax / 2), text: `${Z} →` },
  { p: project(0, yMax + 0.5, zMax), text: `↑ ${Y}` },
].map((d) => ({ x: d.p.px, y: d.p.py, name: d.text }));

const lineSeries = (points, color, width) => ({
  type: "line",
  data: points,
  color,
  lineWidth: width,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});
const labelSeries = (points, size) => ({
  type: "scatter",
  data: points,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    style: { color: t.inkSoft, fontSize: size, fontWeight: "normal", textOutline: "none" },
  },
});

// The color scale is drawn with the core renderer once the chart has laid out.
function drawColorLegend(chart) {
  const barWidth = 240;
  const barHeight = 14;
  const barX = chart.chartWidth - barWidth - 60;
  const barY = 64;
  const labelCss = { color: t.inkSoft, fontSize: "14px" };
  chart.renderer.text(`Δ Temp vs. ${SETPOINT_C}°C setpoint`, barX, barY - 8).css(labelCss).add();
  chart.renderer
    .rect(barX, barY, barWidth, barHeight)
    .attr({
      fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.divMarks },
      stroke: t.inkSoft,
      "stroke-width": 1,
    })
    .add();
  chart.renderer.text(`${-colorRange}°C`, barX, barY + barHeight + 18).css(labelCss).add();
  chart.renderer.text(`+${colorRange}°C`, barX + barWidth - 30, barY + barHeight + 18).css(labelCss).add();
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function onLoad() {
        drawColorLegend(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Data Center Thermal Sensors · scatter-3d · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    pointFormat:
      `${X}: {point.origX:.1f}<br/>${Z}: {point.origZ:.1f}<br/>` +
      `${Y}: {point.origY:.1f}<br/>${COLOR}: {point.colorValue:.1f}`,
  },
  plotOptions: { series: { animation: false } },
  series: [
    ...floorLines.map((line) => lineSeries(line, t.grid, 1)),
    lineSeries(heightAxisLine, t.inkSoft, 1.5),
    ...heightTickLines.map((line) => lineSeries(line, t.inkSoft, 1.5)),
    labelSeries(heightTickLabels, "14px"),
    labelSeries(axisLabelPoints, "15px"),
    {
      type: "scatter",
      name: "Sensors",
      data: sensorPoints,
      showInLegend: false,
      // The midpoint of the ramp equals the page color, so an ink stroke keeps near-zero points visible.
      marker: { symbol: "circle", lineColor: t.inkSoft, lineWidth: 1 },
    },
  ],
});
