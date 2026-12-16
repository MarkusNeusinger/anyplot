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
const POINT_ALPHA = 0.82;
const FRAME_HEIGHT = 27; // height of the frame in projected units, whatever the data range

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
const CLUSTERS = [
  { x: 8, z: 6, biasC: -0.6, n: 46 }, // Row A
  { x: 24, z: 14, biasC: 2.6, n: 50 }, // Row B, hot aisle
  { x: 34, z: 4, biasC: 0.4, n: 44 }, // Row C
];
const data = CLUSTERS.flatMap((cluster) =>
  Array.from({ length: cluster.n }, () => {
    const aisle = Math.min(Math.max(cluster.x + gaussian() * 3.2, 0), 40);
    const depth = Math.min(Math.max(cluster.z + gaussian() * 3.2, 0), 20);
    const height = Math.min(Math.max(0.3 + rand() * 2.4, 0), 3);
    const deviation = cluster.biasC + (height - 1.5) * 1.15 + gaussian() * 0.7;
    return { [AISLE]: aisle, [HEIGHT]: height, [DEPTH]: depth, [DEVIATION]: deviation };
  }),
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
const heightScale = FRAME_HEIGHT / yAx.max;
const ticksOf = (ax) => Array.from({ length: Math.round(ax.max / ax.step) + 1 }, (_, i) => +(i * ax.step).toFixed(6));

function project(x, y, z) {
  return {
    px: (x - z) * Math.cos(ISO_ANGLE),
    py: (x + z) * Math.sin(ISO_ANGLE) + y * heightScale,
  };
}
const gridLine = (a, b) => [project(...a), project(...b)].map((p) => [p.px, p.py]);

// Diverging marks ramp (grey midpoint), interpolated by hand: a plain scatter
// series does not take part in colorAxis coloring.
const devs = rows.map((d) => d[DEVIATION]).filter((v) => v != null);
const absSorted = devs.map(Math.abs).sort((a, b) => a - b);
const range = Math.max(2, Math.ceil(absSorted[Math.floor(absSorted.length * 0.95)] / 2) * 2);
const stops = t.divMarks;
function divergingColor(value) {
  if (value == null) return stops[1][1];
  const frac = Math.min(Math.max((value + range) / (2 * range), 0), 1);
  const i = frac < stops[1][0] ? 0 : 1;
  const local = (frac - stops[i][0]) / (stops[i + 1][0] - stops[i][0]);
  return Highcharts.color(stops[i][1]).tweenTo(Highcharts.color(stops[i + 1][1]), local);
}

const sensorPoints = rows.map((d) => {
  const { px, py } = project(d[AISLE], d[HEIGHT], d[DEPTH]);
  return {
    x: px,
    y: py,
    color: Highcharts.color(divergingColor(d[DEVIATION])).setOpacity(POINT_ALPHA).get(),
    origX: d[AISLE],
    origY: d[HEIGHT],
    origZ: d[DEPTH],
    colorValue: d[DEVIATION],
    marker: { radius: 10 - (d[DEPTH] / zAx.max) * 5 }, // farther rows sit smaller, a depth cue
  };
});

// Frame: floor grid, a height axis at the left corner, and numeric ticks on all three axes
const xTicks = ticksOf(xAx);
const zTicks = ticksOf(zAx);
const yTicks = ticksOf(yAx);
const floorLines = [
  ...zTicks.map((z) => gridLine([0, 0, z], [xAx.max, 0, z])),
  ...xTicks.map((x) => gridLine([x, 0, 0], [x, 0, zAx.max])),
];
const heightAxisLine = gridLine([0, 0, zAx.max], [0, yAx.max, zAx.max]);
const heightTickLines = yTicks.map((h) => gridLine([0, h, zAx.max], [0.9, h, zAx.max]));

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
  tickLabel(project(0, yAx.max * 1.15, zAx.max), `↑ ${HEIGHT}`),
];

// Color bar: the core renderer draws it once the chart has laid out, reading
// the same stops that color the points.
const barTicks = [-range, -range / 2, 0, range / 2, range];
const signed = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}°C`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginLeft: 70,
    marginRight: 60,
    marginTop: 90,
    marginBottom: 70,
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
  xAxis: { visible: false, minPadding: 0.03, maxPadding: 0.03 },
  yAxis: { visible: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    pointFormat:
      `${AISLE}: {point.origX:.1f}<br/>${DEPTH}: {point.origZ:.1f}<br/>` +
      `${HEIGHT}: {point.origY:.1f}<br/>Δ Temp: {point.colorValue:.1f}°C`,
  },
  plotOptions: {
    series: { animation: false, cropThreshold: Infinity },
  },
  series: [
    ...floorLines.map((line) => ({
      type: "line",
      data: line,
      color: t.grid,
      lineWidth: 1,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    })),
    ...[heightAxisLine, ...heightTickLines].map((line) => ({
      type: "line",
      data: line,
      color: t.inkSoft,
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    })),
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
      marker: { symbol: "circle", lineColor: t.inkSoft, lineWidth: 1 },
    },
  ],
});
