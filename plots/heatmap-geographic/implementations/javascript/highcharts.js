// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// --- Basemap chrome (not data — Imprint palette only governs data colors) --
const BLOCK_FILL = THEME === "light" ? "#EDE9DA" : "#26261F";
const STREET_COLOR = THEME === "light" ? "rgba(107,106,99,0.4)" : "rgba(168,167,159,0.35)";

// --- Layout constants --------------------------------------------------------
// The mount is a fixed 1600×900 CSS box (harness renders at deviceScaleFactor 2
// -> 3200×1800 PNG). Margins are set explicitly so the plot-area pixel size is
// known at codegen time, letting a district bounding box be chosen whose aspect
// ratio matches plotWidth/plotHeight — that keeps the density grid cells square
// instead of stretched (1 km must map to the same pixel count on both axes).
const MOUNT_WIDTH = 1600;
const MOUNT_HEIGHT = 900;
const MARGIN_LEFT = 80;
const MARGIN_RIGHT = 40;
const MARGIN_TOP = 110;
const MARGIN_BOTTOM = 170; // x-axis title/ticks + gap + hand-drawn gradient legend
const PLOT_WIDTH = MOUNT_WIDTH - MARGIN_LEFT - MARGIN_RIGHT;
const PLOT_HEIGHT = MOUNT_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM;

// Illustrative shopping-street district, not a real place.
const LAT0 = 45.42;
const LON0 = -75.7;
const KM_PER_DEG_LAT = 110.57;
const KM_PER_DEG_LON = 111.32 * Math.cos((LAT0 * Math.PI) / 180);

const X_RANGE_KM = 2.4; // district width — a long commercial corridor
const Y_RANGE_KM = (X_RANGE_KM * PLOT_HEIGHT) / PLOT_WIDTH; // locks pixel aspect
const X_MIN = -X_RANGE_KM / 2;
const X_MAX = X_RANGE_KM / 2;
const Y_MIN = -Y_RANGE_KM / 2;
const Y_MAX = Y_RANGE_KM / 2;
const PX_PER_KM = PLOT_WIDTH / X_RANGE_KM;

// --- Deterministic PRNG (browser has no seeded RNG) --------------------------
let lcgState = 42;
function nextRandom() {
  lcgState = (lcgState * 1103515245 + 12345) % 2147483648;
  return lcgState / 2147483648;
}
function jitter(spread) {
  // Sum of 3 uniforms centred on 0 — cheap approx-normal, bounded, deterministic.
  return ((nextRandom() + nextRandom() + nextRandom() - 1.5) / 1.5) * spread;
}

// --- Data: anonymized, opted-in foot-traffic pings near a shopping district --
// (latitude, longitude) only — value defaults to 1, i.e. pure point density,
// as used for retail site-selection analysis.
const HOTSPOTS = [
  { name: "Transit Station Plaza", cx: -1.0, cy: 0.08, spread: 0.14, weight: 0.34 },
  { name: "Mall Food Court", cx: -0.15, cy: -0.05, spread: 0.16, weight: 0.3 },
  { name: "Boutique Row", cx: 0.55, cy: 0.1, spread: 0.22, weight: 0.22 },
  { name: "Farmers Market Square", cx: 1.0, cy: -0.02, spread: 0.12, weight: 0.14 },
];
const N_PINGS = 1600;

// Fixed landmark reference points (away from every hotspot) so the basemap
// reads as a real district layout, not just a density surface.
const LANDMARKS = [
  { name: "Clock Tower", x: -0.55, y: -0.32 },
  { name: "Public Library", x: 0.12, y: 0.36 },
];

const pings = [];
HOTSPOTS.forEach((hotspot) => {
  const target = Math.round(N_PINGS * hotspot.weight);
  for (let i = 0; i < target; i++) {
    const x = hotspot.cx + jitter(hotspot.spread);
    const y = hotspot.cy + jitter(hotspot.spread * 0.6);
    if (x < X_MIN || x > X_MAX || y < Y_MIN || y > Y_MAX) continue;
    pings.push({
      x,
      y,
      lat: Math.round((LAT0 + y / KM_PER_DEG_LAT) * 10000) / 10000,
      lon: Math.round((LON0 + x / KM_PER_DEG_LON) * 10000) / 10000,
    });
  }
});

// --- Kernel density estimation on a regular grid -----------------------------
// A Gaussian KDE turns the discrete pings into the continuous intensity surface
// the spec calls for (as opposed to e.g. hexagonal binning). BANDWIDTH_KM sets
// how far each ping's influence spreads — tuned to this district's ~2.4 km
// scale so adjacent hotspots blend smoothly without merging into one blob.
const BANDWIDTH_KM = 0.085;
const GRID_COLS = 240; // cells across the part in view, at the opening view and after every zoom
const CELL_PX = PLOT_WIDTH / GRID_COLS;
const GRID_ROWS = Math.round(PLOT_HEIGHT / CELL_PX); // square cells in pixels
const TWO_BW_SQ = 2 * BANDWIDTH_KM * BANDWIDTH_KM;
const CUTOFF_KM = 3.2 * BANDWIDTH_KM; // skip pings beyond ~3.2 sigma — negligible contribution

// KDE density at the cell centres of a GRID_COLS x GRID_ROWS grid over the given km window
const kdeGrid = (xLo, xHi, yLo, yHi) => {
  const stepX = (xHi - xLo) / GRID_COLS;
  const stepY = (yHi - yLo) / GRID_ROWS;
  const grid = [];
  for (let row = 0; row < GRID_ROWS; row++) {
    const cy = yLo + (row + 0.5) * stepY;
    for (let col = 0; col < GRID_COLS; col++) {
      const cx = xLo + (col + 0.5) * stepX;
      let density = 0;
      for (let p = 0; p < pings.length; p++) {
        const dx = pings[p].x - cx;
        if (dx > CUTOFF_KM || dx < -CUTOFF_KM) continue;
        const dy = pings[p].y - cy;
        if (dy > CUTOFF_KM || dy < -CUTOFF_KM) continue;
        density += Math.exp(-(dx * dx + dy * dy) / TWO_BW_SQ);
      }
      grid.push({ x: cx, y: cy, density });
    }
  }
  return grid;
};

// the opening view fixes the density that maps to the top of the ramp, so zoomed views keep their colors
const openingGrid = kdeGrid(X_MIN, X_MAX, Y_MIN, Y_MAX);
const maxDensity = Math.max(...openingGrid.map((cell) => cell.density));

// --- Map density -> Imprint sequential gradient + alpha ----------------------
// The core Highcharts bundle has no heatmap/colorAxis module (see
// prompts/library/highcharts.md), so each cell's fill is computed by hand — a
// gamma-boosted interpolation across the Imprint fields ramp (t.seqFields), with
// alpha scaling so near-zero cells stay transparent and the basemap shows
// through underneath (per spec: "sequential colormap ... with transparency").
// the [r, g, b] at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const MAX_ALPHA = 0.92;
const RENDER_THRESHOLD = 0.01; // skip cells that would be invisible anyway
const FADE_END = 0.2; // alpha rises from 0 at the threshold to full here, so the edge fades out

// Each fill is the ramp colour already mixed with the land colour by its opacity: a plain opaque
// rgb value, so neighbouring markers overlap without the overlap doubling any alpha.
const LAND_RGB = [0, 1, 2].map((k) => parseInt(BLOCK_FILL.slice(1 + 2 * k, 3 + 2 * k), 16));
const heatPoints = (grid) => {
  const points = [];
  grid.forEach((cell) => {
    const frac = maxDensity > 0 ? Math.min(1, cell.density / maxDensity) : 0;
    if (frac < RENDER_THRESHOLD) return;
    const boosted = Math.pow(frac, 0.6); // lifts mid-range density into visible contrast
    const rgb = rampAt(t.seqFields, boosted);
    const fade = Math.min(1, (frac - RENDER_THRESHOLD) / (FADE_END - RENDER_THRESHOLD));
    const alpha = MAX_ALPHA * fade;
    const mixed = rgb.map((c, k) => Math.round(c * alpha + LAND_RGB[k] * (1 - alpha)));
    points.push({
      x: cell.x,
      y: cell.y,
      lat: Math.round((LAT0 + cell.y / KM_PER_DEG_LAT) * 10000) / 10000,
      lon: Math.round((LON0 + cell.x / KM_PER_DEG_LON) * 10000) / 10000,
      frac: Math.round(frac * 1000) / 1000,
      color: `rgb(${mixed[0]},${mixed[1]},${mixed[2]})`,
    });
  });
  return points;
};
const heatCells = heatPoints(openingGrid);

// --- Schematic street grid — basemap context beneath the density surface ----
// Irregular spacing plus major/minor line weights (avenues vs. side streets)
// and one diagonal boulevard, so the basemap reads as an actual district
// layout rather than a uniform grid. Each line is its own tiny series (not one
// multi-segment series) so Highcharts never re-sorts the two endpoints by x,
// which would otherwise scramble the grid.
const STREET_LINE_BASE = {
  type: "line",
  color: STREET_COLOR,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 2, // above the density cells (zIndex 1), so streets stay visible through the hot spots
};
const AVENUE_STYLE = { lineWidth: 1.5, dashStyle: "ShortDash" }; // major streets
const SIDE_STREET_STYLE = { lineWidth: 1, dashStyle: "Dash" }; // minor streets
const AVENUE_X_FRACS = [0.14, 0.52, 0.88];
const SIDE_STREET_X_FRACS = [0.32, 0.7];
const AVENUE_Y_FRACS = [0.26, 0.74];
const SIDE_STREET_Y_FRACS = [0.12, 0.45, 0.6, 0.9];
const streetGridSeries = [
  ...AVENUE_X_FRACS.map((f) => ({
    ...STREET_LINE_BASE,
    ...AVENUE_STYLE,
    data: [
      [X_MIN + f * X_RANGE_KM, Y_MAX],
      [X_MIN + f * X_RANGE_KM, Y_MIN],
    ],
  })),
  ...SIDE_STREET_X_FRACS.map((f) => ({
    ...STREET_LINE_BASE,
    ...SIDE_STREET_STYLE,
    data: [
      [X_MIN + f * X_RANGE_KM, Y_MAX],
      [X_MIN + f * X_RANGE_KM, Y_MIN],
    ],
  })),
  ...AVENUE_Y_FRACS.map((f) => ({
    ...STREET_LINE_BASE,
    ...AVENUE_STYLE,
    data: [
      [X_MIN, Y_MIN + f * Y_RANGE_KM],
      [X_MAX, Y_MIN + f * Y_RANGE_KM],
    ],
  })),
  ...SIDE_STREET_Y_FRACS.map((f) => ({
    ...STREET_LINE_BASE,
    ...SIDE_STREET_STYLE,
    data: [
      [X_MIN, Y_MIN + f * Y_RANGE_KM],
      [X_MAX, Y_MIN + f * Y_RANGE_KM],
    ],
  })),
  {
    ...STREET_LINE_BASE,
    ...AVENUE_STYLE,
    data: [
      [X_MIN, Y_MIN + 0.1 * Y_RANGE_KM],
      [X_MIN + 0.62 * X_RANGE_KM, Y_MAX],
    ],
  }, // diagonal boulevard cutting across the grid
];

// Moves each overlay (zone name, landmark) to its km position and hides it once out of view
const placeOverlays = (chart, overlays) => {
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  overlays.forEach((o) => {
    const inView = o.x >= xAxis.min && o.x <= xAxis.max && (o.y === null || (o.y >= yAxis.min && o.y <= yAxis.max));
    const px = xAxis.toPixels(o.x, false);
    const py = o.y === null ? null : yAxis.toPixels(o.y, false);
    o.parts.forEach((part) => {
      part.el.attr({ x: px + part.dx });
      if (py !== null) part.el.attr({ y: py + part.dy });
      part.el.attr({ visibility: inView ? "inherit" : "hidden" });
    });
  });
};

// --- Chart --------------------------------------------------------------------
const title = "heatmap-geographic · javascript · highcharts · anyplot.ai";

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      type: "scatter",
      backgroundColor: "transparent",
      plotBackgroundColor: BLOCK_FILL,
      animation: false,
      style: { fontFamily: "inherit" },
      marginLeft: MARGIN_LEFT,
      marginRight: MARGIN_RIGHT,
      marginTop: MARGIN_TOP,
      marginBottom: MARGIN_BOTTOM,
      zooming: { type: "xy" }, // interactive HTML: drag to zoom into any part of the surface
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
      text: title,
      align: "left",
      style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
      text: `${N_PINGS.toLocaleString()} anonymized foot-traffic pings smoothed into a Gaussian KDE surface (bandwidth ${Math.round(BANDWIDTH_KM * 1000)} m) — drag to zoom`,
      align: "left",
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
      min: X_MIN,
      max: X_MAX,
      startOnTick: false,
      endOnTick: false,
      title: { text: "km east of district center", style: { color: t.inkSoft, fontSize: "16px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineWidth: 0,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    yAxis: {
      min: Y_MIN,
      max: Y_MAX,
      startOnTick: false,
      endOnTick: false,
      title: { text: "km north of district center", style: { color: t.inkSoft, fontSize: "16px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineWidth: 0,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    legend: { enabled: false },
    tooltip: {
      backgroundColor: t.elevatedBg,
      borderColor: t.inkSoft,
      style: { color: t.ink, fontSize: "13px" },
      useHTML: false,
    },
    plotOptions: {
      series: { animation: false },
    },
    series: [
      ...streetGridSeries,
      {
        name: "Ping density",
        type: "scatter",
        data: heatCells,
        showInLegend: false,
        zIndex: 1,
        marker: {
          symbol: "square",
          radius: CELL_PX / 2 + 0.5, // neighbours overlap by half a pixel: no seams, and opaque fills never double
          lineWidth: 0,
          states: { hover: { enabled: false } },
        },
        turboThreshold: 0,
        tooltip: {
          pointFormatter() {
            return (
              `Relative density: ${(this.frac * 100).toFixed(0)}%<br/>` +
              `≈ ${this.lat}°N, ${Math.abs(this.lon)}°W`
            );
          },
        },
      },
    ],
  },
  function (chart) {
    const r = chart.renderer;
    const xAxis = chart.xAxis[0];
    const yAxis = chart.yAxis[0];

    // Color bar below the plot, aligned to its left edge
    const x0 = chart.plotLeft;
    const y0 = chart.plotTop + chart.plotHeight + 68;
    const barWidth = 260;
    const barHeight = 16;
    r.text("Relative ping density", x0, y0 - 10).css({ color: t.inkSoft, fontSize: "14px", fontWeight: "600" }).add();
    r.rect(x0, y0, barWidth, barHeight, 3)
      .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqFields }, "stroke-width": 0 })
      .add();
    r.text("Low", x0, y0 + barHeight + 20).css({ color: t.inkSoft, fontSize: "14px" }).add();
    r.text("High", x0 + barWidth, y0 + barHeight + 20).attr({ align: "right" }).css({ color: t.inkSoft, fontSize: "14px" }).add();

    // Hot spot names in the margin band above the plot area, and landmark squares with
    // labels: each stays at its own km position, so a zoom moves it and hides it once out of view
    const overlays = [];
    HOTSPOTS.forEach((h) => {
      const label = r
        .text(h.name, 0, chart.plotTop - 10)
        .attr({ align: "center" })
        .css({ color: t.ink, fontSize: "13px", fontWeight: "700" })
        .add();
      overlays.push({ x: h.cx, y: null, parts: [{ el: label, dx: 0, dy: null }] });
    });
    LANDMARKS.forEach((lm) => {
      const square = r.rect(0, 0, 10, 10).attr({ fill: t.inkSoft, opacity: 0.6, "stroke-width": 0, zIndex: 2 }).add();
      const label = r.text(lm.name, 0, 0).css({ color: t.inkSoft, fontSize: "12px", fontWeight: "600" }).add();
      overlays.push({
        x: lm.x,
        y: lm.y,
        parts: [
          { el: square, dx: -5, dy: -5 },
          { el: label, dx: 10, dy: 4 },
        ],
      });
    });
    placeOverlays(chart, overlays);

    // After every zoom and reset: the cells are computed anew for the part in view, 240 across
    // (a cell is always CELL_PX wide on screen, so the marker radius stays half of it plus 0.5 px)
    let shownView = [X_MIN, X_MAX, Y_MIN, Y_MAX].join();
    Highcharts.addEvent(chart, "redraw", () => {
      placeOverlays(chart, overlays);
      const view = [xAxis.min, xAxis.max, yAxis.min, yAxis.max];
      if (view.join() === shownView) return;
      shownView = view.join();
      chart.series[chart.series.length - 1].setData(heatPoints(kdeGrid(...view)), true);
    });
  },
);
