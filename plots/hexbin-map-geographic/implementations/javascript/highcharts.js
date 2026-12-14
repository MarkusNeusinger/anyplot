// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Constants
// The mount is a fixed 1600×900 CSS box (harness renders at deviceScaleFactor 2
// -> 3200×1800 PNG). Margins are set explicitly so the plot area pixel size is
// known up front; the km bounding box is then fitted to that pixel aspect, which
// keeps the hand-tiled hexagons regular (1 km = the same pixels on both axes).
const MOUNT_WIDTH = 1600;
const MOUNT_HEIGHT = 900;
const MARGIN_LEFT = 85;
const MARGIN_RIGHT = 50;
const MARGIN_TOP = 110;
const MARGIN_BOTTOM = 195; // x-axis title/ticks + gap + hand-drawn gradient legend
const PLOT_WIDTH = MOUNT_WIDTH - MARGIN_LEFT - MARGIN_RIGHT;
const PLOT_HEIGHT = MOUNT_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM;

// Fictional coastal service area — illustrative reference point, not a real place.
const LAT0 = 41.85;
const LON0 = -71.35;
const KM_PER_DEG_LAT = 110.57;
const KM_PER_DEG_LON = 111.32 * Math.cos((LAT0 * Math.PI) / 180);

// Hexagon size — configurable: smaller = more detail, larger = more overview.
const HEX_RADIUS_KM = 0.28;
const MAX_ALPHA_LOSS = 0.2; // hexagons stay opaque at the low end, fall to 0.8 at the top
const SQRT3 = Math.sqrt(3);

// Base-map shoreline of Meridian Bay in km east/north of the reference point:
// water lies south of this wavy curve.
function shoreKm(x) {
  return -0.5 + 0.4 * Math.sin((x / 8) * Math.PI * 1.4 + 0.6);
}

// Columns: set these to your data's column names
const LAT = "Latitude"; // role: lat
const LON = "Longitude"; // role: lon
const FARE = "Fare (USD)"; // role: value
const ZONE = "Demand zone"; // role: extra

// Data: replace this block with your own records, one object per pickup
const data = (() => {
  // Deterministic PRNG (browser has no seeded RNG)
  let state = 42;
  const next = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  // Sum of 3 uniforms centred on 0 — cheap approx-normal, bounded, deterministic.
  const jitter = (spread) => ((next() + next() + next() - 1.5) / 1.5) * spread;

  const total = 4000;
  // Offsets in km from the reference point; the Waterfront pickups sit on a pier,
  // so they may dip below the shoreline and overlap the water polygon.
  const hotspots = [
    { name: "Downtown", cx: -1.3, cy: 0.9, spread: 0.85, weight: 0.38, waterMargin: 0.05 },
    { name: "Transit Hub", cx: 0.35, cy: 1.1, spread: 0.55, weight: 0.27, waterMargin: 0.05 },
    { name: "Waterfront Promenade", cx: 1.6, cy: -0.15, spread: 0.5, weight: 0.2, waterMargin: -0.22 },
    { name: "North Residential", cx: -2.5, cy: 1.3, spread: 1.0, weight: 0.15, waterMargin: 0.05 },
  ];
  const rows = [];
  hotspots.forEach((h) => {
    const target = Math.round(total * h.weight);
    let placed = 0;
    let attempts = 0;
    while (placed < target && attempts < target * 20) {
      attempts += 1;
      const x = h.cx + jitter(h.spread);
      const y = h.cy + jitter(h.spread);
      if (x < -4 || x > 4 || y < -1.6 || y > 1.6) continue;
      if (y < shoreKm(x) + h.waterMargin) continue; // no pickups on open water
      const fare = Math.max(4, 7 + Math.hypot(x - h.cx, y - h.cy) * 1.4 + jitter(3));
      rows.push({
        [LAT]: LAT0 + y / KM_PER_DEG_LAT,
        [LON]: LON0 + x / KM_PER_DEG_LON,
        [FARE]: Math.round(fare * 100) / 100,
        [ZONE]: h.name,
      });
      placed += 1;
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LAT] != null && d[LON] != null);
const points = rows.map((d) => ({
  x: (d[LON] - LON0) * KM_PER_DEG_LON,
  y: (d[LAT] - LAT0) * KM_PER_DEG_LAT,
  value: d[FARE],
  zone: d[ZONE],
}));

// Axis limits come from the data, padded by one hexagon and fitted to the pixel aspect
const xs = points.map((p) => p.x);
const ys = points.map((p) => p.y);
const pad = 2 * HEX_RADIUS_KM;
const spanX = Math.max(Math.max(...xs) - Math.min(...xs) + 2 * pad, ((Math.max(...ys) - Math.min(...ys) + 2 * pad) * PLOT_WIDTH) / PLOT_HEIGHT);
const spanY = (spanX * PLOT_HEIGHT) / PLOT_WIDTH;
const midX = (Math.max(...xs) + Math.min(...xs)) / 2;
const midY = (Math.max(...ys) + Math.min(...ys)) / 2;
const X_MIN = midX - spanX / 2;
const X_MAX = midX + spanX / 2;
const Y_MIN = midY - spanY / 2;
const Y_MAX = midY + spanY / 2;
const HEX_RADIUS_PX = (HEX_RADIUS_KM * PLOT_WIDTH) / spanX;

// Hexagonal binning (pointy-top axial grid, cube-rounded)
function cubeRound(qf, rf) {
  const sf = -qf - rf;
  let rq = Math.round(qf);
  let rs = Math.round(sf);
  let rr = Math.round(rf);
  const dq = Math.abs(rq - qf);
  const ds = Math.abs(rs - sf);
  const dr = Math.abs(rr - rf);
  if (dq > ds && dq > dr) rq = -rs - rr;
  else if (ds > dr) rs = -rq - rr;
  else rr = -rq - rs;
  return { q: rq, r: rr };
}

const bins = new Map();
points.forEach((p) => {
  const { q, r } = cubeRound(((SQRT3 / 3) * p.x - p.y / 3) / HEX_RADIUS_KM, ((2 / 3) * p.y) / HEX_RADIUS_KM);
  const key = `${q},${r}`;
  let bin = bins.get(key);
  if (!bin) {
    bin = {
      x: HEX_RADIUS_KM * (SQRT3 * q + (SQRT3 / 2) * r),
      y: HEX_RADIUS_KM * 1.5 * r,
      count: 0,
      sum: 0,
      zones: new Map(),
    };
    bins.set(key, bin);
  }
  bin.count += 1;
  bin.sum += p.value;
  bin.zones.set(p.zone, (bin.zones.get(p.zone) ?? 0) + 1);
});

const hexCells = Array.from(bins.values()).map((bin) => {
  const [zone] = [...bin.zones.entries()].sort((a, b) => b[1] - a[1])[0];
  return {
    x: bin.x,
    y: bin.y,
    count: bin.count,
    sum: Math.round(bin.sum),
    mean: Math.round((bin.sum / bin.count) * 10) / 10,
    lat: Math.round((LAT0 + bin.y / KM_PER_DEG_LAT) * 1000) / 1000,
    lon: Math.round((LON0 + bin.x / KM_PER_DEG_LON) * 1000) / 1000,
    zone,
  };
});
const minCount = Math.min(...hexCells.map((c) => c.count));
const maxCount = Math.max(...hexCells.map((c) => c.count));

// The core Highcharts bundle has no heatmap/colorAxis module, so each cell's fill
// is computed by hand along the Imprint sequential ramp for fields (cells that fill
// the plot), blended linearly in sRGB between its [position, hex] stops.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
hexCells.forEach((c) => {
  const frac = maxCount > minCount ? (c.count - minCount) / (maxCount - minCount) : 1;
  const [r, g, b] = rampAt(t.seqFields, frac);
  // Translucent so the base map shows through: opacity falls from 1 at the low end
  c.color = `rgba(${r},${g},${b},${1 - MAX_ALPHA_LOSS * frac})`;
});

// Bay waters: area under the shoreline, sampled across the visible x range
const shoreSamples = Array.from({ length: 41 }, (_, i) => {
  const x = X_MIN + (i / 40) * (X_MAX - X_MIN);
  return [x, shoreKm(x)];
});

// Schematic street grid — base-map context beyond the shoreline. Each line is its
// own tiny series so Highcharts never re-sorts the two endpoints by x.
const streetRgb = [1, 3, 5].map((k) => parseInt(t.inkSoft.slice(k, k + 2), 16));
const streetLineColor = `rgba(${streetRgb.join(",")},0.45)`;
const streetLine = (pointsOfLine) => ({
  type: "line",
  data: pointsOfLine,
  color: streetLineColor,
  lineWidth: 1,
  dashStyle: "Dash",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 0,
});
const streetGridSeries = [
  ...[0.2, 0.4, 0.6, 0.8].map((f) => streetLine([[X_MIN + f * (X_MAX - X_MIN), Y_MAX], [X_MIN + f * (X_MAX - X_MIN), Y_MIN]])),
  ...[0.35, 0.55, 0.75].map((f) => streetLine([[X_MIN, Y_MIN + f * (Y_MAX - Y_MIN)], [X_MAX, Y_MIN + f * (Y_MAX - Y_MIN)]])),
];

// Custom pointy-top hexagon marker symbol (a core SVGRenderer feature)
Highcharts.SVGRenderer.prototype.symbols.hexagon = function (x, y, w, h) {
  const cx = x + w / 2;
  const cy = y + h / 2;
  const radius = w / 2;
  const path = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (-90 + 60 * i);
    path.push(i === 0 ? "M" : "L", cx + radius * Math.cos(angle), cy + radius * Math.sin(angle));
  }
  path.push("Z");
  return path;
};

// Three densest demand zones, each at its peak cell, named above the plot area
const peakByZone = new Map();
hexCells.forEach((c) => {
  const best = peakByZone.get(c.zone);
  if (!best || c.count > best.count) peakByZone.set(c.zone, c);
});
const topZones = [...peakByZone.entries()].sort((a, b) => b[1].count - a[1].count).slice(0, 3);

const title = "hexbin-map-geographic · javascript · highcharts · anyplot.ai";

function drawColorLegend(chart) {
  const r = chart.renderer;
  const x0 = chart.plotLeft;
  const y0 = chart.plotTop + chart.plotHeight + 68;
  const barWidth = 260;
  const barHeight = 16;
  r.text("Pickups per cell (count)", x0, y0 - 10)
    .css({ color: t.inkSoft, fontSize: "14px", fontWeight: "600" })
    .add();
  r.rect(x0, y0, barWidth, barHeight, 3)
    .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqFields }, "stroke-width": 0 })
    .add();
  r.text(String(minCount), x0, y0 + barHeight + 18).css({ color: t.inkSoft, fontSize: "12px" }).add();
  r.text(String(maxCount), x0 + barWidth - 14, y0 + barHeight + 18).css({ color: t.inkSoft, fontSize: "12px" }).add();
}

function drawWaterLabel(chart) {
  const px = chart.xAxis[0].toPixels(X_MIN + 0.35 * (X_MAX - X_MIN), false);
  const py = chart.yAxis[0].toPixels(Y_MIN + 0.15, false);
  chart.renderer
    .text("Meridian Bay (water)", px, py)
    .css({ color: t.inkSoft, fontSize: "13px", fontStyle: "italic" })
    .add();
}

// Placed in the margin band above the plot area, which no hexagon can reach
function drawZoneLabels(chart) {
  let lastPx = -Infinity;
  topZones
    .map(([name, cell]) => [name, chart.xAxis[0].toPixels(cell.x, false)])
    .sort((a, b) => a[1] - b[1])
    .forEach(([name, px]) => {
      if (px - lastPx < 150) return; // keep names from colliding
      lastPx = px;
      chart.renderer
        .text(name, px, chart.plotTop - 10)
        .attr({ align: "center" })
        .css({ color: t.ink, fontSize: "13px", fontWeight: "700" })
        .add();
    });
}

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      type: "scatter",
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
      marginLeft: MARGIN_LEFT,
      marginRight: MARGIN_RIGHT,
      marginTop: MARGIN_TOP,
      marginBottom: MARGIN_BOTTOM,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: { text: title, align: "left", style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
    subtitle: {
      text: `${rows.length.toLocaleString("en-US")} ride-hailing pickups aggregated into ${HEX_RADIUS_KM} km hexagonal cells near Meridian Bay — hover a cell for total & average fare`,
      align: "left",
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
      min: X_MIN,
      max: X_MAX,
      startOnTick: false,
      endOnTick: false,
      title: { text: "km east of reference point", style: { color: t.inkSoft, fontSize: "16px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      gridLineWidth: 1,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    yAxis: {
      min: Y_MIN,
      max: Y_MAX,
      startOnTick: false,
      endOnTick: false,
      title: { text: "km north of reference point", style: { color: t.inkSoft, fontSize: "16px" } },
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      gridLineWidth: 1,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    legend: { enabled: false },
    tooltip: { backgroundColor: t.elevatedBg, borderColor: t.inkSoft, style: { color: t.ink, fontSize: "13px" }, useHTML: false },
    plotOptions: { series: { animation: false } },
    series: [
      ...streetGridSeries,
      {
        name: "Bay waters",
        type: "area",
        data: shoreSamples,
        threshold: Y_MIN,
        color: "rgba(68,103,163,0.16)",
        lineWidth: 1.5,
        lineColor: "rgba(68,103,163,0.5)",
        marker: { enabled: false },
        enableMouseTracking: false,
        showInLegend: false,
        zIndex: 1,
      },
      {
        name: "Hex cells",
        type: "scatter",
        data: hexCells,
        showInLegend: false,
        zIndex: 2,
        marker: {
          symbol: "hexagon",
          radius: HEX_RADIUS_PX,
          lineWidth: 1,
          lineColor: t.pageBg,
          states: { hover: { lineWidthPlus: 1, lineColor: t.ink } },
        },
        tooltip: {
          pointFormatter() {
            return (
              `<b>${this.count} pickups</b><br/>` +
              `Total fare: $${this.sum}<br/>` +
              `Avg fare: $${this.mean}<br/>` +
              `≈ ${this.lat}°N, ${Math.abs(this.lon)}°W`
            );
          },
        },
      },
    ],
  },
  function (chart) {
    drawColorLegend(chart);
    drawWaterLabel(chart);
    drawZoneLabels(chart);
  },
);
