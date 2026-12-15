// anyplot.ai
// windbarb-basic: Wind Barb Plot for Meteorological Data
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;


// Columns: set these to your data's column names
const X = "Longitude (° from reference)"; // role: x
const Y = "Latitude (° from reference)"; // role: y
const U = "Zonal wind u (kt)"; // role: u
const V = "Meridional wind v (kt)"; // role: v

// Data
// Small fixed-seed LCG — no network, no Math.random(), fully reproducible.
function makeLcg(seed) {
  let s = seed >>> 0;
  return function () {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}
const rand = makeLcg(20260615);

// Grid of surface weather stations over a synoptic map. Positions carry a
// little jitter around a regular lattice so barbs stay legible (no overlap)
// while looking like a real observation network rather than a perfect grid.
const COLS = 9;
const ROWS = 6;
const SPAN_X = 90; // degrees longitude, arbitrary reference frame
const SPAN_Y = 55; // degrees latitude
const cx = SPAN_X / 2;
const cy = SPAN_Y / 2;

const stations = [];
for (let row = 0; row < ROWS; row++) {
  for (let col = 0; col < COLS; col++) {
    const x = (col / (COLS - 1)) * SPAN_X + (rand() - 0.5) * 4;
    const y = (row / (ROWS - 1)) * SPAN_Y + (rand() - 0.5) * 4;

    // Synthetic flow: a cyclonic gyre near the map centre (low-pressure
    // system) superposed on a background westerly, in u/v knots.
    const dx = x - cx;
    const dy = y - cy;
    const r = Math.sqrt(dx * dx + dy * dy) + 1e-6;
    const rotSpeed = 34 * Math.exp(-r / 24);
    const u = (-dy / r) * rotSpeed + 7 + (rand() - 0.5) * 3; // eastward component
    const v = (dx / r) * rotSpeed + (rand() - 0.5) * 3; // northward component

    stations.push({ [X]: x, [Y]: y, [U]: u, [V]: v });
  }
}
// Force a couple of calm stations (< 2.5 kt) so the "open circle" notation
// actually appears in the plot, per the specification's notes.
const calmA = Math.floor(COLS * 1.5);
const calmB = stations.length - calmA;
stations[calmA][U] = 0.5;
stations[calmA][V] = -0.3;
stations[calmB][U] = -0.4;
stations[calmB][V] = 0.6;
// Force one station past 50 kt so the pennant (triangle) glyph actually
// renders in the data itself, not only in the static notation key.
const pennantIdx = Math.floor(stations.length / 2);
stations[pennantIdx][U] = 34;
stations[pennantIdx][V] = -38;
const data = stations;

// Plot: reads only data and the constants above
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const xLo = Math.min(...xs);
const xHi = Math.max(...xs);
const yLo = Math.min(...ys);
const yHi = Math.max(...ys);
const xMin = xLo - (xHi - xLo) * 0.12;
const xMax = xHi + (xHi - xLo) * 0.12;
const yMin = yLo - (yHi - yLo) * 0.14;
const yMax = yHi + (yHi - yLo) * 0.14;

// --- Wind barb glyph ---------------------------------------------------------
// Meteorological convention: the staff points toward the direction the wind
// blows FROM; short barb = 5 kt, full barb = 10 kt, pennant (triangle) = 50 kt,
// rounded to the nearest 5 kt; calm (< 2.5 kt) draws as a bare open circle.
// Barbs are attached on a fixed side of the staff (Northern-Hemisphere
// convention) walking from the tip back toward the station, angled back
// toward the base like a feather rather than straight perpendicular.
const SHAFT_LEN = 44;
const BARB_LEN = 15;
const BARB_GAP = 8;
const CALM_RADIUS = 6;
const BARB_ANGLE = (55 * Math.PI) / 180; // degrees off the reverse-staff direction

function windBarbShapes(cxPx, cyPx, u, v, color) {
  const speedRaw = Math.sqrt(u * u + v * v);
  if (speedRaw < 2.5) {
    return [{ tag: "circle", cx: cxPx, cy: cyPx, r: CALM_RADIUS, color }];
  }

  // Compass bearing (0 = N, 90 = E) the wind is blowing TOWARD, then flipped
  // 180° to get the direction the staff points (toward the wind's origin).
  const toBearing = (Math.atan2(u, v) * 180) / Math.PI;
  const fromBearing = toBearing + 180;
  const rad = (fromBearing * Math.PI) / 180;
  const ux = Math.sin(rad);
  const uy = -Math.cos(rad);
  // Fixed perpendicular side for the barbs (consistent across all stations),
  // then angled back toward the staff's base for an authentic feather look
  // instead of a straight 90° tick mark.
  const px = -uy;
  const py = ux;
  const bpx = -ux * Math.cos(BARB_ANGLE) + px * Math.sin(BARB_ANGLE);
  const bpy = -uy * Math.cos(BARB_ANGLE) + py * Math.sin(BARB_ANGLE);

  const tipX = cxPx + ux * SHAFT_LEN;
  const tipY = cyPx + uy * SHAFT_LEN;

  const shapes = [
    {
      tag: "path",
      d: [
        ["M", cxPx, cyPx],
        ["L", tipX, tipY],
      ],
      color,
      fill: "none",
    },
  ];

  let speed = Math.round(speedRaw / 5) * 5;
  const pennants = Math.floor(speed / 50);
  speed -= pennants * 50;
  const fullBarbs = Math.floor(speed / 10);
  speed -= fullBarbs * 10;
  const halfBarb = speed >= 5 ? 1 : 0;

  let pos = SHAFT_LEN;
  for (let i = 0; i < pennants; i++) {
    const bx = cxPx + ux * pos;
    const by = cyPx + uy * pos;
    const nx = cxPx + ux * (pos - BARB_GAP);
    const ny = cyPx + uy * (pos - BARB_GAP);
    const tx = bx + bpx * BARB_LEN;
    const ty = by + bpy * BARB_LEN;
    shapes.push({
      tag: "path",
      d: [["M", bx, by], ["L", tx, ty], ["L", nx, ny], ["Z"]],
      color,
      fill: color,
    });
    pos -= BARB_GAP;
  }
  for (let i = 0; i < fullBarbs; i++) {
    const bx = cxPx + ux * pos;
    const by = cyPx + uy * pos;
    const tx = bx + bpx * BARB_LEN;
    const ty = by + bpy * BARB_LEN;
    shapes.push({
      tag: "path",
      d: [
        ["M", bx, by],
        ["L", tx, ty],
      ],
      color,
      fill: "none",
    });
    pos -= BARB_GAP;
  }
  if (halfBarb) {
    const bx = cxPx + ux * pos;
    const by = cyPx + uy * pos;
    const tx = bx + bpx * (BARB_LEN / 2);
    const ty = by + bpy * (BARB_LEN / 2);
    shapes.push({
      tag: "path",
      d: [
        ["M", bx, by],
        ["L", tx, ty],
      ],
      color,
      fill: "none",
    });
  }

  return shapes;
}

function paintShape(renderer, group, shape) {
  if (shape.tag === "circle") {
    renderer
      .circle(shape.cx, shape.cy, shape.r)
      .attr({ fill: "none", stroke: shape.color, "stroke-width": 2 })
      .add(group);
  } else {
    renderer
      .path(shape.d)
      .attr({
        fill: shape.fill === "none" ? "none" : shape.color,
        stroke: shape.color,
        "stroke-width": 2,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
      .add(group);
  }
}

function drawBarbs(chart) {
  if (chart.barbGroup) chart.barbGroup.destroy();
  chart.barbGroup = chart.renderer.g("wind-barbs").add();

  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  data.forEach((d) => {
    const px = xAxis.toPixels(d[X], false);
    const py = yAxis.toPixels(d[Y], false);
    windBarbShapes(px, py, d[U], d[V], t.palette[0]).forEach((shape) =>
      paintShape(chart.renderer, chart.barbGroup, shape),
    );
  });

  drawLegendKey(chart);
}

// --- Notation key (barb glyphs are unfamiliar without a legend) ------------
function drawLegendKey(chart) {
  if (chart.barbLegendGroup) chart.barbLegendGroup.destroy();
  const renderer = chart.renderer;
  const group = renderer.g("wind-barb-key").add();
  chart.barbLegendGroup = group;

  // Lives in the reserved right margin (chart.marginRight below), never over
  // the plot area, so it can never occlude a station's barb.
  const boxW = 200;
  const boxH = 316;
  const boxX = chart.plotLeft + chart.plotWidth + 16;
  const boxY = chart.plotTop + 8;

  renderer
    .rect(boxX, boxY, boxW, boxH, 6)
    .attr({
      fill: t.elevatedBg,
      stroke: t.grid,
      "stroke-width": 1,
    })
    .add(group);

  renderer
    .text("Wind speed (kt)", boxX + 14, boxY + 22)
    .attr({ zIndex: 5 })
    .css({ color: t.ink, fontSize: "13px", fontWeight: "600" })
    .add(group);

  const entries = [
    { label: "Calm (< 2.5)", u: 0, v: 0 },
    { label: "5", u: 0, v: -5 },
    { label: "10", u: 0, v: -10 },
    { label: "25", u: 0, v: -25 },
    { label: "50", u: 0, v: -50 },
  ];
  const rowY0 = boxY + 74; // staffs rise SHAFT_LEN above each row's base
  const rowGap = SHAFT_LEN + 14;
  const iconX = boxX + 34;
  entries.forEach((entry, i) => {
    const rowY = rowY0 + i * rowGap;
    windBarbShapes(iconX, rowY, entry.u, entry.v, t.inkSoft).forEach((shape) =>
      paintShape(renderer, group, shape),
    );
    renderer
      .text(entry.label, boxX + 64, rowY - SHAFT_LEN / 2 + 4)
      .css({ color: t.inkSoft, fontSize: "12px" })
      .add(group);
  });
}

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 240, // reserves the notation-key panel outside the data area
    style: { fontFamily: "inherit" },
    events: {
      render: function () {
        drawBarbs(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "windbarb-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Surface station network · staff points toward the wind's origin · barbs encode speed",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: xMin,
    max: xMax,
    startOnTick: false,
    endOnTick: false,
    title: {
      text: X,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    title: {
      text: Y,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    scatter: { marker: { enabled: false } },
  },
  series: [
    {
      name: "Stations",
      data: data.map((d) => [d[X], d[Y]]),
      marker: { enabled: false },
    },
  ],
});
