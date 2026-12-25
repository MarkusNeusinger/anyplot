// anyplot.ai
// windrose-basic: Wind Rose Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

// Only the core `highcharts` bundle is loaded (no highcharts-more), so the
// native polar chart type isn't available. We build the wind rose's stacked
// polar wedges with the core SVG renderer's built-in `arc` primitive (the
// same donut-slice geometry pie charts use internally) instead — the same
// renderer-overlay technique the radar-basic implementation uses.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction (deg)"; // role: direction
const SPEED = "Wind speed bin (m/s, lower bound)"; // role: speed
const FREQUENCY = "Frequency (% of hours)"; // role: frequency
const SPEED_UNIT = "m/s";

// Data: one invented year of hourly winds in a river valley running northwest to
// southeast, pre-aggregated into 16 direction sectors x 4 speed bins. The 16
// direction totals sum to 100%. The valley channels the wind: NW and SE are the
// longest spokes, NE, ENE, SW and WSW are nearly empty, and most strong (6+ m/s)
// winds blow from WNW to NNW.
const data = (() => {
  const lowerBounds = [0, 2, 4, 6];
  // share of hours (%) from each direction, per speed bin (0-2, 2-4, 4-6, 6+ m/s), N first, clockwise
  const shares = [
    [2.4, 1.7, 1.0, 0.5], // N
    [1.5, 1.0, 0.6, 0.2], // NNE
    [1.2, 0.7, 0.4, 0.1], // NE
    [1.0, 0.6, 0.4, 0.1], // ENE
    [1.6, 1.2, 0.8, 0.3], // E
    [3.2, 2.7, 1.8, 0.5], // ESE
    [4.6, 3.9, 2.4, 0.7], // SE
    [3.9, 3.3, 2.1, 0.5], // SSE
    [2.2, 1.6, 0.9, 0.3], // S
    [1.7, 1.2, 0.7, 0.2], // SSW
    [1.2, 0.8, 0.5, 0.1], // SW
    [1.0, 0.7, 0.4, 0.1], // WSW
    [2.2, 1.6, 1.0, 0.4], // W
    [2.4, 2.8, 2.6, 1.7], // WNW
    [2.8, 3.6, 4.1, 3.3], // NW
    [2.7, 3.1, 3.0, 2.2], // NNW
  ];
  return shares.flatMap((bins, i) =>
    bins.map((value, k) => ({
      [DIRECTION]: (i * 360) / shares.length,
      [SPEED]: lowerBounds[k],
      [FREQUENCY]: value,
    }))
  );
})();

// Plot: reads only data and the constants above
const directionDegs = [...new Set(data.map((d) => d[DIRECTION]))].sort((a, b) => a - b);
const speedLowers = [...new Set(data.map((d) => d[SPEED]))].sort((a, b) => a - b);
const n = directionDegs.length;
const COMPASS = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const directionLabel = (deg) => (n === COMPASS.length ? COMPASS[Math.round(deg / 22.5) % 16] : `${Math.round(deg)}°`);
const DIRECTIONS = directionDegs.map(directionLabel);
const SPEED_BINS = speedLowers.map((lower, k) =>
  k < speedLowers.length - 1 ? `${lower}-${speedLowers[k + 1]} ${SPEED_UNIT}` : `${lower}+ ${SPEED_UNIT}`
);

// freq[i][k]: percentage of observations from direction i in speed bin k
const freq = directionDegs.map((deg) =>
  speedLowers.map((lower) =>
    data
      .filter((d) => d[DIRECTION] === deg && d[SPEED] === lower && d[FREQUENCY] != null)
      .reduce((sum, d) => sum + d[FREQUENCY], 0)
  )
);
const directionTotals = freq.map((bins) => bins.reduce((sum, v) => sum + v, 0));
const maxTotal = Math.max(...directionTotals);

// Imprint sequential marks ramp (calm -> strong) for the stacked speed bins:
// the theme's `t.seqMarks` stops, sampled evenly (wedges are bars on the page).
const rampAt = (stops, frac) => {
  const hi = stops.findIndex(([pos]) => pos >= frac);
  if (hi <= 0) return stops[Math.max(hi, 0)][1];
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  const a = [1, 3, 5].map((p) => parseInt(c0.slice(p, p + 2), 16));
  const b = [1, 3, 5].map((p) => parseInt(c1.slice(p, p + 2), 16));
  const f = (frac - p0) / (p1 - p0);
  return `#${a.map((v, i) => Math.round(v + (b[i] - v) * f).toString(16).padStart(2, "0")).join("")}`;
};
const speedColors = SPEED_BINS.map((_, k) => rampAt(t.seqMarks, SPEED_BINS.length > 1 ? k / (SPEED_BINS.length - 1) : 0));

const TITLE = "windrose-basic · javascript · highcharts · anyplot.ai";
const titleFs = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length))) + "px";

// --- Chart (empty core chart used as a canvas for the renderer overlay) ----
const chart = Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [120, 70, 90, 70],
  },
  credits: { enabled: false },
  title: { text: TITLE, style: { color: t.ink, fontSize: titleFs, fontWeight: "600" } },
  subtitle: { text: "Wind from each direction (% of hours)", style: { color: t.inkSoft, fontSize: "17px" } },
  xAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  yAxis: { visible: false, gridLineWidth: 0, lineWidth: 0, tickLength: 0 },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink },
    formatter() {
      const p = this.point.custom;
      return `<b>${p.direction}, ${p.speedBin}: ${p.value.toFixed(1)}%</b>`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Fix the (visible: false) axes to a known pixel-space extent so a real
// scatter series can be data-bound at the same polar-projected coordinates
// the renderer overlay uses below — the PNG stays untouched while the
// interactive HTML gets genuine hoverable Highcharts points.
chart.xAxis[0].setExtremes(0, chart.plotWidth, false);
chart.yAxis[0].setExtremes(0, chart.plotHeight, false);

// --- Geometry ----------------------------------------------------------------
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const outerR = Math.min(chart.plotWidth, chart.plotHeight) / 2 - 60;

const RING_STEP = Math.max(1, Math.round(maxTotal / 3.4)); // percentage points per grid ring
const maxRing = Math.ceil((maxTotal * 1.15) / RING_STEP) * RING_STEP;
const radiusFor = (value) => (value / maxRing) * outerR;

// Angle 0 (North) points straight up; sectors proceed clockwise like a
// compass. `renderer.arc` uses 0 = right, -PI/2 = up, increasing clockwise.
const sectorWidth = (2 * Math.PI) / n;
const wedgeGap = sectorWidth * 0.08;
const angleOf = (i) => -Math.PI / 2 + i * sectorWidth;

// --- Radial grid rings + scale labels -----------------------------------------
// Rings and their labels sit above the wedges so every scale value stays
// legible; each label carries a page-colored backing to read over the data.
const ringLabelAngle = angleOf(2.5); // between NE and ENE, where the spokes are shortest
for (let level = RING_STEP; level <= maxRing; level += RING_STEP) {
  const r = radiusFor(level);
  chart.renderer.circle(cx, cy, r).attr({ stroke: t.grid, "stroke-width": 1, fill: "none", zIndex: 3 }).add();
  // the label sits just outside its ring, centered on the ring-label angle
  const ringLabel = chart.renderer
    .label(`${level}%`, 0, 0, "rect", null, null, false)
    .attr({ fill: t.pageBg, padding: 3, r: 3, zIndex: 4 })
    .css({ fontSize: "14px", color: t.inkSoft, fontFamily: "inherit" })
    .add();
  const box = ringLabel.getBBox();
  ringLabel.attr({
    x: cx + (r + 22) * Math.cos(ringLabelAngle) - box.width / 2,
    y: cy + (r + 22) * Math.sin(ringLabelAngle) - box.height / 2,
  });
}

// --- Direction spokes + compass labels ----------------------------------------
const CARDINALS = new Set([0, n / 4, n / 2, (3 * n) / 4]); // N, E, S, W
DIRECTIONS.forEach((label, i) => {
  const angle = angleOf(i);
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  chart.renderer
    .path(["M", cx, cy, "L", cx + outerR * cos, cy + outerR * sin])
    .attr({ stroke: t.grid, "stroke-width": 1, zIndex: 0 })
    .add();

  const isCardinal = CARDINALS.has(i);
  const [lx, ly] = [cx + (outerR + 24) * cos, cy + (outerR + 24) * sin];
  const align = cos > 0.3 ? "left" : cos < -0.3 ? "right" : "center";
  chart.renderer
    .text(label, lx, ly + sin * 6 + 5)
    .attr({ align, zIndex: 5 })
    .css({
      fontSize: isCardinal ? "16px" : "13px",
      fontWeight: isCardinal ? "700" : "400",
      color: isCardinal ? t.ink : t.inkSoft,
      fontFamily: "inherit",
    })
    .add();
});

// --- Stacked wedge segments + invisible tooltip anchors -----------------------
const points = [];
const wedges = [];
DIRECTIONS.forEach((direction, i) => {
  const start = angleOf(i) - sectorWidth / 2 + wedgeGap / 2;
  const end = angleOf(i) + sectorWidth / 2 - wedgeGap / 2;
  const midAngle = (start + end) / 2;
  let cumulative = 0;

  freq[i].forEach((value, k) => {
    const rInner = radiusFor(cumulative);
    const rOuter = radiusFor(cumulative + value);
    wedges.push(
      chart.renderer
        .arc(cx, cy, rOuter, rInner, start, end)
        .attr({ fill: speedColors[k], stroke: t.pageBg, "stroke-width": 1, zIndex: 2 })
        .add()
    );

    const midR = (rInner + rOuter) / 2;
    const px = cx + midR * Math.cos(midAngle);
    const py = cy + midR * Math.sin(midAngle);
    points.push({
      x: px - chart.plotLeft,
      y: chart.plotTop + chart.plotHeight - py,
      color: speedColors[k],
      custom: { direction, speedBin: SPEED_BINS[k], value },
    });
    cumulative += value;
  });
});

chart.addSeries(
  {
    type: "scatter",
    name: "Frequency",
    enableMouseTracking: true,
    stickyTracking: false,
    animation: false,
    marker: {
      enabled: false,
      radius: 10,
      states: { hover: { enabled: true, radius: 10, lineWidth: 0 } },
    },
    data: points,
  },
  false
);
chart.redraw();

// Hovering anywhere on a segment shows the tooltip of its data point.
wedges.forEach((wedge, idx) => {
  wedge
    .on("mouseover", () => chart.tooltip.refresh(chart.series[0].points[idx]))
    .on("mouseout", () => chart.tooltip.hide(0));
});

// --- Legend (speed-bin ramp) --------------------------------------------------
const chipSize = 14;
const chipGap = 26;
const legendFs = 14;
const chipTextWidths = SPEED_BINS.map((label) => label.length * 7.6);
const legendWidth = SPEED_BINS.reduce(
  (sum, _label, i) => sum + chipSize + 10 + chipTextWidths[i] + (i < SPEED_BINS.length - 1 ? chipGap : 0),
  0
);
let legendX = cx - legendWidth / 2;
const legendY = chart.plotTop + chart.plotHeight + 46;

SPEED_BINS.forEach((label, i) => {
  chart.renderer.rect(legendX, legendY - chipSize / 2, chipSize, chipSize, 3).attr({ fill: speedColors[i], zIndex: 5 }).add();
  chart.renderer
    .text(label, legendX + chipSize + 10, legendY + chipSize / 2 - 2)
    .attr({ align: "left", zIndex: 5 })
    .css({ fontSize: `${legendFs}px`, color: t.ink, fontFamily: "inherit" })
    .add();
  legendX += chipSize + 10 + chipTextWidths[i] + chipGap;
});
