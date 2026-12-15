// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Grid x"; // role: x
const Y = "Grid y"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: idealized vortex/eddy flow field u = -y + 0.2x, v = x + 0.2y on a
// 12x12 grid (a rotating current with a slight outward drift, as in eddies)
const GRID = 12;
const data = Array.from({ length: GRID * GRID }, (_, n) => {
  const x = -6 + Math.floor(n / GRID) * (12 / (GRID - 1));
  const y = -6 + (n % GRID) * (12 / (GRID - 1));
  return { [X]: x, [Y]: y, [U]: -y + 0.2 * x, [V]: x + 0.2 * y };
});

// Plot: reads only data and the constants above
const magnitudes = data.map((d) => Math.hypot(d[U], d[V]));
const maxMagnitude = Math.max(...magnitudes);
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const stepX = (xMax - xMin) / Math.max(1, new Set(xs).size - 1) || 1;
const stepY = (yMax - yMin) / Math.max(1, new Set(ys).size - 1) || 1;

// Fixed plot margins make the pixel size of a data unit known up front, so the
// arrowheads can be drawn with a true angle in data coordinates.
const MARGIN = { top: 90, right: 170, bottom: 80, left: 80 };
const plotWidth = window.ANYPLOT_SIZE.width - MARGIN.left - MARGIN.right;
const plotHeight = window.ANYPLOT_SIZE.height - MARGIN.top - MARGIN.bottom;
const pxPerX = plotWidth / (xMax - xMin + 2 * stepX);
const pxPerY = plotHeight / (yMax - yMin + 2 * stepY);

// One scale for the whole field: the longest arrow spans ~90% of the grid
// spacing, so no arrow reaches its neighbor.
const ARROW_SCALE = (Math.min(stepX, stepY) * 0.9) / maxMagnitude;

// Imprint sequential ramp for marks, interpolated between its stops
const hexToRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const colorForMagnitude = (magnitude) => {
  const f = Math.min(1, magnitude / maxMagnitude);
  const k = Math.max(1, t.seqMarks.findIndex(([pos]) => pos >= f));
  const [p0, h0] = t.seqMarks[k - 1];
  const [p1, h1] = t.seqMarks[k];
  const g = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const [r0, g0, b0] = hexToRgb(h0);
  const [r1, g1, b1] = hexToRgb(h1);
  return `rgb(${Math.round(r0 + (r1 - r0) * g)}, ${Math.round(g0 + (g1 - g0) * g)}, ${Math.round(b0 + (b1 - b0) * g)})`;
};

// Each arrow is one line series colored by its magnitude: shaft from tail to
// tip, then the two barbs of the head back from the tip.
const arrowSeries = data.map((d, n) => {
  const dx = (d[U] * ARROW_SCALE) / 2;
  const dy = (d[V] * ARROW_SCALE) / 2;
  const tipX = d[X] + dx;
  const tipY = d[Y] + dy;
  const lenPx = Math.hypot(2 * dx * pxPerX, 2 * dy * pxPerY);
  const angle = Math.atan2(2 * dy * pxPerY, 2 * dx * pxPerX);
  const barbPx = Math.min(11, lenPx * 0.45);
  const barb = (side) => ({
    [X]: tipX - (Math.cos(angle + side * 0.45) * barbPx) / pxPerX,
    [Y]: tipY - (Math.sin(angle + side * 0.45) * barbPx) / pxPerY,
  });
  return {
    type: "line",
    name: "Vector",
    color: colorForMagnitude(magnitudes[n]),
    lineWidth: 2.2,
    marker: { enabled: false },
    data: [
      [d[X] - dx, d[Y] - dy],
      [tipX, tipY],
      [barb(1)[X], barb(1)[Y]],
      [tipX, tipY],
      [barb(-1)[X], barb(-1)[Y]],
    ],
  };
});

// Color bar: a thick vertical line on its own axes in the right margin,
// colored by y-zones taken from the same ramp.
const BAR_STEPS = 48;
const barMax = Math.ceil(maxMagnitude);
const barZones = Array.from({ length: BAR_STEPS }, (_, s) => ({
  value: (barMax * (s + 1)) / BAR_STEPS,
  color: colorForMagnitude((barMax * (s + 0.5)) / BAR_STEPS),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    marginTop: MARGIN.top,
    marginRight: MARGIN.right,
    marginBottom: MARGIN.bottom,
    marginLeft: MARGIN.left,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "quiver-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Idealized vortex/eddy flow field · arrow color + length encode vector magnitude",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: [{
    min: xMin - stepX,
    max: xMax + stepX,
    startOnTick: false,
    endOnTick: false,
    tickInterval: stepX,
    tickPositions: [...new Set(xs)],
    gridLineWidth: 1,
    title: { text: X + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value:.1f}", style: { color: t.inkSoft, fontSize: "13px" } },
  }, {
    left: MARGIN.left + plotWidth + 20,
    width: 24,
    min: -1,
    max: 1,
    visible: false,
  }],
  yAxis: [{
    min: yMin - stepY,
    max: yMax + stepY,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [...new Set(ys)],
    title: { text: Y + " position", style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value:.1f}", style: { color: t.inkSoft, fontSize: "13px" } },
  }, {
    top: MARGIN.top + 10,
    height: plotHeight - 20,
    min: 0,
    max: barMax,
    opposite: true,
    startOnTick: false,
    endOnTick: false,
    tickInterval: 2,
    gridLineWidth: 0,
    lineWidth: 0,
    tickLength: 0,
    title: { text: "‖v‖ (speed)", rotation: 0, align: "high", textAlign: "center", x: -34, y: -24, style: { color: t.inkSoft, fontSize: "14px" } },
    labels: { style: { color: t.inkSoft, fontSize: "13px" } },
  }],
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false, enableMouseTracking: false } },
  series: [
    ...arrowSeries,
    {
      type: "line",
      name: "‖v‖ (speed)",
      xAxis: 1,
      yAxis: 1,
      data: [[0, 0], [0, barMax]],
      zones: barZones,
      color: barZones[BAR_STEPS - 1].color,
      lineWidth: 16,
      linecap: "butt",
      marker: { enabled: false },
    },
  ],
});
