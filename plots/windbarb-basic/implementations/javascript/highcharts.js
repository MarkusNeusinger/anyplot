// anyplot.ai
// windbarb-basic: Wind Barb Plot for Meteorological Data
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;


// Columns: set these to your data's column names
const X = "Longitude (°E)"; // role: x
const Y = "Latitude (°N)"; // role: y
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
// while looking like a real observation network over north-western Europe rather than a perfect grid.
const COLS = 9;
const ROWS = 6;
const LON0 = -12; // western edge, degrees east
const LAT0 = 48; // southern edge, degrees north
const SPAN_X = 24; // degrees longitude
const SPAN_Y = 14; // degrees latitude
const cx = LON0 + SPAN_X / 2;
const cy = LAT0 + SPAN_Y / 2;

const stations = [];
for (let row = 0; row < ROWS; row++) {
  for (let col = 0; col < COLS; col++) {
    const x = LON0 + (col / (COLS - 1)) * SPAN_X + (rand() - 0.5) * 0.7;
    const y = LAT0 + (row / (ROWS - 1)) * SPAN_Y + (rand() - 0.5) * 0.7;

    // Synthetic flow: a cyclonic gyre near the map centre (low-pressure
    // system) superposed on a background westerly, in u/v knots.
    const dx = x - cx;
    const dy = y - cy;
    const r = Math.sqrt(dx * dx + dy * dy) + 1e-6;
    const rotSpeed = 34 * Math.exp(-r / 7);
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
// The staff points toward the direction the wind blows FROM; half barb = 5 kt,
// full barb = 10 kt, pennant = 50 kt, rounded to the nearest 5 kt; calm
// (< 2.5 kt) is a bare open circle. Every feather sits on the same side of the
// staff, leaning outward away from the station. The path is relative to the station.
const SHAFT_LEN = 52;
const BARB_LEN = 20;
const BARB_GAP = 9;
const CALM_RADIUS = 6;
const STROKE = 2.5;
const BARB_ANGLE = (60 * Math.PI) / 180; // feather vs. outward staff: 120° from the staff toward the station

function barbPath(u, v) {
  const speedRaw = Math.sqrt(u * u + v * v);
  if (speedRaw < 2.5) return null;

  const fromBearing = (Math.atan2(u, v) * 180) / Math.PI + 180;
  const rad = (fromBearing * Math.PI) / 180;
  const ux = Math.sin(rad);
  const uy = -Math.cos(rad);
  const bx = ux * Math.cos(BARB_ANGLE) - uy * Math.sin(BARB_ANGLE);
  const by = uy * Math.cos(BARB_ANGLE) + ux * Math.sin(BARB_ANGLE);

  const path = [["M", 0, 0], ["L", ux * SHAFT_LEN, uy * SHAFT_LEN]];
  let speed = Math.round(speedRaw / 5) * 5;
  const pennants = Math.floor(speed / 50);
  speed -= pennants * 50;
  const fullBarbs = Math.floor(speed / 10);
  const halfBarb = speed - fullBarbs * 10 >= 5 ? 1 : 0;

  let pos = SHAFT_LEN;
  for (let i = 0; i < pennants; i++) {
    path.push(
      ["M", ux * pos, uy * pos],
      ["L", ux * pos + bx * BARB_LEN, uy * pos + by * BARB_LEN],
      ["L", ux * (pos - BARB_GAP), uy * (pos - BARB_GAP)],
      ["Z"],
    );
    pos -= BARB_GAP;
  }
  for (let i = 0; i < fullBarbs + halfBarb; i++) {
    const len = i < fullBarbs ? BARB_LEN : BARB_LEN / 2;
    path.push(["M", ux * pos, uy * pos], ["L", ux * pos + bx * len, uy * pos + by * len]);
    pos -= BARB_GAP;
  }
  return path;
}

// Highcharts passes a symbol function the marker box; the barb is drawn
// around its centre, so each station gets its own registered marker symbol.
const symbols = Highcharts.SVGRenderer.prototype.symbols;
const points = data.map((d, i) => {
  const path = barbPath(d[U], d[V]);
  const point = { x: d[X], y: d[Y] };
  if (path === null) {
    point.marker = { symbol: "circle", radius: CALM_RADIUS, fillColor: "transparent" };
    return point;
  }
  symbols[`barb${i}`] = (x, y, w, h) =>
    path.map((seg) => (seg.length === 1 ? seg : [seg[0], x + w / 2 + seg[1], y + h / 2 + seg[2]]));
  point.marker = { symbol: `barb${i}`, radius: 4, fillColor: t.palette[0] };
  return point;
});

// --- Chart -------------------------------------------------------------------
const chart = Highcharts.chart("container", {
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 240, // reserves the notation-key panel outside the data area
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "windbarb-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Synthetic surface station network over north-western Europe · staff points toward the wind's origin · barbs encode speed",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: xMin,
    max: xMax,
    startOnTick: false,
    endOnTick: false,
    title: { text: X, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value}°", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    title: { text: Y, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value}°", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    scatter: { marker: { enabled: true, lineWidth: STROKE, lineColor: t.palette[0] } },
  },
  series: [{ name: "Stations", data: points }],
});

// --- Notation key: lives in the reserved right margin, never over a station ---
const key = chart.renderer.g("wind-barb-key").add();
const boxW = 200;
const boxH = 384;
const boxX = chart.plotLeft + chart.plotWidth + 16;
const boxY = chart.plotTop + 8;
chart.renderer
  .rect(boxX, boxY, boxW, boxH, 6)
  .attr({ fill: t.elevatedBg, stroke: t.grid, "stroke-width": 1 })
  .add(key);
chart.renderer
  .text("Wind speed (kt)", boxX + 14, boxY + 22)
  .css({ color: t.ink, fontSize: "14px", fontWeight: "600" })
  .add(key);

const keyEntries = [
  { label: "Calm (< 2.5)", u: 0, v: 0 },
  { label: "5", u: 0, v: -5 },
  { label: "10", u: 0, v: -10 },
  { label: "25", u: 0, v: -25 },
  { label: "50", u: 0, v: -50 },
];
// A glyph reaches SHAFT_LEN + BARB_LEN * sin(30°) above its row, so the row pitch
// keeps a clear gap of well over two line widths between neighbouring glyphs.
const rowY0 = boxY + 48;
const rowGap = SHAFT_LEN + BARB_LEN / 2 + 16;
const iconX = boxX + 34;
keyEntries.forEach((entry, i) => {
  const rowY = rowY0 + i * rowGap;
  const path = barbPath(entry.u, entry.v);
  if (path === null) {
    chart.renderer
      .circle(iconX, rowY, CALM_RADIUS)
      .attr({ fill: "none", stroke: t.inkSoft, "stroke-width": STROKE })
      .add(key);
  } else {
    chart.renderer
      .path(path.map((seg) => (seg.length === 1 ? seg : [seg[0], iconX + seg[1], rowY + seg[2]])))
      .attr({
        fill: t.inkSoft,
        stroke: t.inkSoft,
        "stroke-width": STROKE,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
      .add(key);
  }
  const labelY = path === null ? rowY + 5 : rowY - SHAFT_LEN / 2 + 5;
  chart.renderer
    .text(entry.label, boxX + 64, labelY)
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add(key);
});
