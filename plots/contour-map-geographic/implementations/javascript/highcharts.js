// anyplot.ai
// contour-map-geographic: Contour Lines on Geographic Map
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// --- Data: synthetic alpine elevation field over a lon/lat survey grid -----
// --- (deterministic sum of peak Gaussians — no RNG needed) -----------------
const LON_MIN = 6.3;
const LON_MAX = 8.7;
const LAT_MIN = 45.15;
const LAT_MAX = 46.5;
const NX = 64;
const NY = 44;

const PEAKS = [
  { lon: 7.05, lat: 45.55, height: 3100, sigma: 0.32 },
  { lon: 7.95, lat: 46.05, height: 2550, sigma: 0.28 },
  { lon: 8.35, lat: 45.35, height: 2050, sigma: 0.26 },
  { lon: 6.7, lat: 46.05, height: 1750, sigma: 0.24 },
];

function elevationAt(lon, lat) {
  let z = 420; // valley floor, meters
  for (const peak of PEAKS) {
    const dLon = lon - peak.lon;
    const dLat = lat - peak.lat;
    const d2 = dLon * dLon + dLat * dLat;
    z += peak.height * Math.exp(-d2 / (2 * peak.sigma * peak.sigma));
  }
  return z;
}

const lons = Array.from(
  { length: NX },
  (_, i) => LON_MIN + (i * (LON_MAX - LON_MIN)) / (NX - 1),
);
const lats = Array.from(
  { length: NY },
  (_, j) => LAT_MIN + (j * (LAT_MAX - LAT_MIN)) / (NY - 1),
);
const grid = lats.map((lat) => lons.map((lon) => elevationAt(lon, lat)));

const flatValues = grid.flat();
const gridMin = Math.min(...flatValues);
const gridMax = Math.max(...flatValues);
const halfDLon = (lons[1] - lons[0]) / 2;
const halfDLat = (lats[1] - lats[0]) / 2;

// --- Locate the single highest grid point for a focal-point callout --------
let peakRow = 0;
let peakCol = 0;
grid.forEach((row, j) => {
  row.forEach((value, i) => {
    if (value > grid[peakRow][peakCol]) {
      peakRow = j;
      peakCol = i;
    }
  });
});
const peakLon = lons[peakCol];
const peakLat = lats[peakRow];

// --- Contour levels: round-number intervals spanning the field -------------
const LEVEL_STEP = 300; // meters
const firstLevel = Math.ceil((gridMin + LEVEL_STEP) / LEVEL_STEP) * LEVEL_STEP;
const levels = [];
for (let lvl = firstLevel; lvl < gridMax; lvl += LEVEL_STEP) levels.push(lvl);

// --- Imprint sequential color scale (single-polarity: low -> high) ---------
// The fields ramp (t.seqFields) is interpolated between its [position, hex]
// stops; colored cells that fill the plot use it opaque.
function seqColor(frac) {
  const stops = t.seqFields;
  const f = Math.max(0, Math.min(1, frac));
  let k = 1;
  while (k < stops.length - 1 && f > stops[k][0]) k++;
  const [p0, c0] = stops[k - 1];
  const [p1, c1] = stops[k];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (f - p0) / (p1 - p0));
}

function isDark(color) {
  const [r, g, b] = Highcharts.color(color).rgba;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b < 140;
}

// --- Marching squares: trace one level's isolines as lon/lat segments ------
function marchingSquares(level) {
  const segments = [];
  const interp = (v0, v1, p0, p1) => {
    const frac = (level - v0) / (v1 - v0);
    return [p0[0] + frac * (p1[0] - p0[0]), p0[1] + frac * (p1[1] - p0[1])];
  };

  for (let j = 0; j < NY - 1; j++) {
    for (let i = 0; i < NX - 1; i++) {
      const x0 = lons[i];
      const x1 = lons[i + 1];
      const y0 = lats[j];
      const y1 = lats[j + 1];
      const bl = grid[j][i];
      const br = grid[j][i + 1];
      const tr = grid[j + 1][i + 1];
      const tl = grid[j + 1][i];
      const bit =
        (tl >= level ? 8 : 0) |
        (tr >= level ? 4 : 0) |
        (br >= level ? 2 : 0) |
        (bl >= level ? 1 : 0);
      if (bit === 0 || bit === 15) continue;

      const top = () => interp(tl, tr, [x0, y1], [x1, y1]);
      const right = () => interp(tr, br, [x1, y1], [x1, y0]);
      const bottom = () => interp(bl, br, [x0, y0], [x1, y0]);
      const left = () => interp(bl, tl, [x0, y0], [x0, y1]);

      // Standard marching-squares case table (TL=8, TR=4, BR=2, BL=1).
      // Cases 5 and 10 are the ambiguous saddle configurations; this table
      // resolves them with a fixed diagonal, which is a common convention.
      const CASES = {
        1: [[left(), bottom()]],
        2: [[bottom(), right()]],
        3: [[left(), right()]],
        4: [[right(), top()]],
        5: [
          [left(), top()],
          [bottom(), right()],
        ],
        6: [[bottom(), top()]],
        7: [[left(), top()]],
        8: [[top(), left()]],
        9: [[top(), bottom()]],
        10: [
          [top(), right()],
          [left(), bottom()],
        ],
        11: [[top(), right()]],
        12: [[right(), left()]],
        13: [[right(), bottom()]],
        14: [[bottom(), left()]],
      };
      segments.push(...CASES[bit]);
    }
  }
  return segments;
}

// --- Stitch disjoint segments into continuous polylines ---------------------
function stitchPolylines(segments) {
  const key = (p) => `${p[0].toFixed(5)},${p[1].toFixed(5)}`;
  const adjacency = new Map();
  segments.forEach((segment, segIdx) => {
    [0, 1].forEach((endIdx) => {
      const k = key(segment[endIdx]);
      if (!adjacency.has(k)) adjacency.set(k, []);
      adjacency.get(k).push({ segIdx, endIdx });
    });
  });

  const used = new Array(segments.length).fill(false);
  const polylines = [];
  for (let i = 0; i < segments.length; i++) {
    if (used[i]) continue;
    used[i] = true;
    const line = [segments[i][0], segments[i][1]];

    let extended = true;
    while (extended) {
      extended = false;
      const candidates = adjacency.get(key(line[line.length - 1])) || [];
      for (const cand of candidates) {
        if (used[cand.segIdx]) continue;
        const seg = segments[cand.segIdx];
        line.push(seg[cand.endIdx === 0 ? 1 : 0]);
        used[cand.segIdx] = true;
        extended = true;
        break;
      }
    }
    extended = true;
    while (extended) {
      extended = false;
      const candidates = adjacency.get(key(line[0])) || [];
      for (const cand of candidates) {
        if (used[cand.segIdx]) continue;
        const seg = segments[cand.segIdx];
        line.unshift(seg[cand.endIdx === 0 ? 1 : 0]);
        used[cand.segIdx] = true;
        extended = true;
        break;
      }
    }
    polylines.push(line);
  }
  return polylines;
}

// --- Build one real Highcharts series per traced polyline -------------------
// Each isoline is genuine point data (hover works), not a decorative overlay.
// Each isoline takes the page's light or dark surface color, whichever
// contrasts with the raster color at its level, so it stays legible on the
// ramp's pale and dark ends alike without changing the raster's colors.
const topLevel = levels[levels.length - 1];
const contourSeries = [];
levels.forEach((level, levelIdx) => {
  const polylines = stitchPolylines(marchingSquares(level)).filter(
    (line) => line.length >= 4,
  );
  if (polylines.length === 0) return;

  const isFocalLevel = level === topLevel;
  const baseColor = seqColor((level - gridMin) / (gridMax - gridMin));
  const lineColor = isDark(baseColor) ? "#FAF8F1" : "#1A1A17";
  const longest = polylines.reduce((a, b) => (b.length > a.length ? b : a));

  polylines.forEach((line) => {
    const midIdx = Math.floor(line.length / 2);
    const showLabel = line === longest && (levelIdx % 2 === 0 || isFocalLevel);
    contourSeries.push({
      name: `${level} m`,
      type: "spline",
      color: lineColor,
      lineWidth: isFocalLevel ? 3.2 : 1.8,
      marker: { enabled: false },
      showInLegend: false,
      zIndex: isFocalLevel ? 5 : 4,
      tooltip: { headerFormat: "", pointFormat: `Elevation isoline: <b>${level} m</b>` },
      data: line.map((p, idx) => {
        const point = { x: p[0], y: p[1] };
        if (showLabel && idx === midIdx) {
          point.dataLabels = {
            enabled: true,
            format: `${level} m`,
            style: { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "none" },
            backgroundColor: t.elevatedBg,
            borderColor: t.inkSoft,
            borderWidth: 1,
            borderRadius: 3,
            padding: 3,
          };
        }
        return point;
      }),
    });
  });
});

// --- Basemap: state borders of France, Italy and Switzerland ---------------
// Lines from Natural Earth (10m admin-0 boundary lines, public domain), clipped
// to the map window and rounded to 0.001 degrees; null breaks between pieces.
const BORDER_LINES = [
  [[7.022,45.925],[7.067,45.89],[7.09,45.881],[7.121,45.876],[7.154,45.877],[7.184,45.88],[7.245,45.898],[7.274,45.91],[7.287,45.913],[7.362,45.908],[7.394,45.916],[7.453,45.946],[7.483,45.955],[7.504,45.957],[7.515,45.967],[7.524,45.978],[7.541,45.984],[7.643,45.966],[7.659,45.96],[7.674,45.95],[7.693,45.931],[7.694,45.929],[7.706,45.926],[7.715,45.927],[7.722,45.93],[7.732,45.93],[7.78,45.918],[7.808,45.918],[7.825,45.915],[7.831,45.914],[7.844,45.919],[7.846,45.923],[7.845,45.928],[7.848,45.938],[7.85,45.94],[7.87,45.94],[7.873,45.959],[7.884,45.974],[7.898,45.982],[7.969,45.993],[7.979,45.995],[7.986,45.999],[7.998,46.011],[7.999,46.013],[8.009,46.028],[8.011,46.03],[8.016,46.058],[8.016,46.069],[8.018,46.081],[8.025,46.091],[8.035,46.097],[8.056,46.098],[8.067,46.101],[8.111,46.127],[8.132,46.159],[8.13,46.196],[8.1,46.236],[8.077,46.25],[8.073,46.254],[8.077,46.262],[8.087,46.272],[8.107,46.286],[8.128,46.292],[8.172,46.299],[8.193,46.309],[8.242,46.354],[8.27,46.364],[8.282,46.37],[8.291,46.378],[8.297,46.388],[8.297,46.398],[8.29,46.401],[8.287,46.405],[8.295,46.418],[8.316,46.434],[8.343,46.444],[8.386,46.45],[8.399,46.452],[8.428,46.449],[8.442,46.435],[8.446,46.412],[8.446,46.382],[8.443,46.353],[8.427,46.302],[8.423,46.276],[8.427,46.251],[8.438,46.235],[8.457,46.225],[8.483,46.218],[8.51,46.208],[8.539,46.188],[8.602,46.123],[8.612,46.119],[8.631,46.115],[8.677,46.096],[8.695,46.095],[8.702,46.098],[8.718,46.108],[8.719,46.108]],
  [[6.654,45.134],[6.667,45.14],[6.676,45.141],[6.694,45.14],[6.702,45.141],[6.711,45.145],[6.729,45.155],[6.736,45.157],[6.771,45.153],[6.808,45.139],[6.827,45.134]],
  [[6.856,45.134],[6.877,45.141],[6.879,45.147],[6.873,45.152],[6.868,45.157],[6.873,45.166],[6.881,45.168],[6.905,45.169],[6.914,45.17],[6.928,45.18],[6.946,45.201],[6.959,45.21],[6.994,45.221],[7.03,45.228],[7.038,45.226],[7.05,45.215],[7.055,45.214],[7.062,45.219],[7.081,45.243],[7.108,45.259],[7.108,45.275],[7.098,45.295],[7.093,45.324],[7.098,45.33],[7.13,45.357],[7.151,45.383],[7.16,45.398],[7.161,45.411],[7.153,45.415],[7.11,45.428],[7.097,45.435],[7.089,45.447],[7.082,45.459],[7.075,45.466],[7.072,45.47],[7.028,45.493],[6.983,45.511],[6.975,45.526],[6.97,45.567],[6.966,45.574],[6.955,45.586],[6.953,45.594],[6.956,45.603],[6.967,45.62],[6.969,45.626],[6.963,45.641],[6.951,45.647],[6.919,45.653],[6.905,45.66],[6.883,45.676],[6.869,45.679],[6.843,45.683],[6.816,45.697],[6.796,45.718],[6.785,45.76],[6.782,45.777],[6.783,45.795],[6.788,45.812],[6.801,45.826],[6.816,45.833],[6.843,45.839],[6.852,45.836],[6.859,45.833],[6.864,45.827],[6.871,45.828],[6.872,45.833],[6.873,45.84],[6.873,45.845],[6.88,45.846],[6.905,45.845],[6.926,45.85],[6.949,45.858],[6.969,45.87],[6.983,45.886],[6.989,45.899],[6.997,45.911],[7.008,45.921],[7.022,45.925]],
  [[6.849,46.085],[6.853,46.09],[6.861,46.097],[6.868,46.105],[6.869,46.112],[6.854,46.123],[6.774,46.135],[6.766,46.152],[6.775,46.186],[6.792,46.222],[6.828,46.269],[6.805,46.297],[6.769,46.323],[6.75,46.346],[6.756,46.357],[6.782,46.378],[6.789,46.395],[6.788,46.405],[6.787,46.414],[6.778,46.424],[6.763,46.429],[6.614,46.456],[6.547,46.457]],
  [[6.547,46.457],[6.483,46.449],[6.398,46.408],[6.365,46.402],[6.332,46.401],[6.302,46.394],[6.281,46.382]],
  [[6.869,46.044],[6.86,46.045],[6.851,46.05],[6.85,46.053],[6.852,46.057],[6.852,46.065],[6.853,46.066],[6.853,46.076],[6.851,46.086]],
  [[6.851,46.086],[6.849,46.085]],
  [[7.022,45.925],[7.015,45.933],[7.01,45.943],[7.003,45.962],[6.991,45.982],[6.988,45.993],[6.983,45.995],[6.915,46.049],[6.892,46.056]],
  [[6.892,46.056],[6.884,46.053],[6.877,46.048],[6.869,46.044]],
];
const borderPoints = BORDER_LINES.flatMap((line) => [...line, null]);
// A wider casing in the page surface color runs under the border line, so the
// border stays legible on the dark summit and on the pale one alike.
const borderCasing = {
  name: "Border casing",
  type: "line",
  color: t.pageBg,
  lineWidth: 7,
  opacity: 0.85,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 2,
  data: borderPoints.map((p) => (p ? { x: p[0], y: p[1] } : null)),
};
const borderSeries = {
  name: "State border",
  type: "line",
  color: t.ink,
  dashStyle: "ShortDashDot",
  lineWidth: 3,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: true,
  zIndex: 3,
  data: borderPoints.map((p) => (p ? { x: p[0], y: p[1] } : null)),
};

// Each country's name stands once, small, on its own side of the borders.
const countrySeries = {
  name: "Countries",
  type: "scatter",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  zIndex: 5,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    style: { color: t.inkSoft, fontSize: "12px", fontWeight: "500", textOutline: "none" },
    backgroundColor: t.elevatedBg,
    borderRadius: 3,
    padding: 3,
  },
  data: [
    { x: 6.5, y: 45.5, name: "France" },
    { x: 7.6, y: 46.33, name: "Switzerland" },
    { x: 8.05, y: 45.5, name: "Italy" },
  ],
};

// --- Highest-peak focal callout (sharpens the terrain read beyond an -------
// --- evenly-weighted four-peak overview) ------------------------------------
const peakSeries = {
  name: "Highest peak",
  type: "scatter",
  color: t.ink,
  marker: {
    enabled: true,
    symbol: "triangle",
    radius: 7,
    fillColor: t.amber,
    lineColor: t.ink,
    lineWidth: 1.5,
  },
  enableMouseTracking: false,
  showInLegend: true,
  zIndex: 6,
  dataLabels: {
    enabled: true,
    format: `Highest peak · ${Math.round(gridMax)} m`,
    y: -16,
    style: { color: t.ink, fontSize: "13px", fontWeight: "700", textOutline: "none" },
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderWidth: 1,
    borderRadius: 3,
    padding: 4,
  },
  data: [{ x: peakLon, y: peakLat }],
};

// --- Map proportions: a degree of longitude is drawn cos(lat) times a degree ---
// --- of latitude (equirectangular at the map's middle latitude) --------------
const mount = document.getElementById("container");
const midLat = (LAT_MIN + LAT_MAX) / 2;
const MARGIN_TOP = 95;
const MARGIN_BOTTOM = 125;
const BAR_ZONE = 190; // color-bar card to the right of the plot
const plotH = mount.clientHeight - MARGIN_TOP - MARGIN_BOTTOM;
const lonDeg = LON_MAX - LON_MIN + 2 * halfDLon;
const latDeg = LAT_MAX - LAT_MIN + 2 * halfDLat;
const plotW = Math.round((plotH * lonDeg * Math.cos((midLat * Math.PI) / 180)) / latDeg);
const marginLeft = Math.round((mount.clientWidth - plotW - BAR_ZONE) / 2);
const marginRight = mount.clientWidth - marginLeft - plotW;

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    marginTop: MARGIN_TOP,
    marginBottom: MARGIN_BOTTOM,
    marginLeft,
    marginRight,
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        // Filled elevation field (core Highcharts has no heatmap/colorAxis
        // module): the surface is sampled once per screen pixel, so the fill
        // is as smooth as the isolines, and placed over the plot area.
        const chart = this;
        const rampSize = 512;
        const ramp = Array.from({ length: rampSize }, (_, k) =>
          Highcharts.color(seqColor(k / (rampSize - 1))).rgba,
        );
        const w = Math.round(chart.plotWidth);
        const h = Math.round(chart.plotHeight);
        const canvas = document.createElement("canvas");
        canvas.width = w;
        canvas.height = h;
        const ctx = canvas.getContext("2d");
        const img = ctx.createImageData(w, h);
        const lonSpan = LON_MAX - LON_MIN + 2 * halfDLon;
        const latSpan = LAT_MAX - LAT_MIN + 2 * halfDLat;
        for (let py = 0; py < h; py++) {
          const lat = LAT_MAX + halfDLat - ((py + 0.5) / h) * latSpan;
          for (let px = 0; px < w; px++) {
            const lon = LON_MIN - halfDLon + ((px + 0.5) / w) * lonSpan;
            const frac = (elevationAt(lon, lat) - gridMin) / (gridMax - gridMin);
            const c = ramp[Math.max(0, Math.min(rampSize - 1, Math.round(frac * (rampSize - 1))))];
            const o = 4 * (py * w + px);
            img.data[o] = c[0];
            img.data[o + 1] = c[1];
            img.data[o + 2] = c[2];
            img.data[o + 3] = 255;
          }
        }
        ctx.putImageData(img, 0, 0);
        chart.renderer
          .image(canvas.toDataURL("image/png"), chart.plotLeft, chart.plotTop, chart.plotWidth, chart.plotHeight)
          .attr({ zIndex: 0 })
          .add();

        // Elevation color bar (core Highcharts has no colorbar widget).
        const barW = 22;
        const barH = 260;
        const barX = chart.plotLeft + chart.plotWidth + 46;
        const barY = chart.plotTop + 34;
        chart.renderer
          .rect(barX - 16, barY - 32, 150, barH + 66, 6)
          .attr({ fill: t.elevatedBg, stroke: t.inkSoft, "stroke-width": 1, zIndex: 6, opacity: 0.94 })
          .add();
        chart.renderer
          .text("Elevation (m)", barX + 38, barY - 10)
          .attr({ align: "center", zIndex: 7 })
          .css({ color: t.ink, fontSize: "14px", fontWeight: "600" })
          .add();
        chart.renderer
          .rect(barX, barY, barW, barH)
          .attr({
            fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqFields },
            stroke: t.inkSoft,
            "stroke-width": 1,
            zIndex: 7,
          })
          .add();
        levels
          .filter((lvl) => lvl % (2 * LEVEL_STEP) === 0)
          .forEach((lvl) => {
            const y = barY + barH * (1 - (lvl - gridMin) / (gridMax - gridMin));
            chart.renderer
              .path(["M", barX + barW, y, "L", barX + barW + 5, y])
              .attr({ stroke: t.inkSoft, "stroke-width": 1, zIndex: 7 })
              .add();
            chart.renderer
              .text(`${lvl} m`, barX + barW + 9, y + 5)
              .attr({ zIndex: 7 })
              .css({ color: t.inkSoft, fontSize: "14px" })
              .add();
          });
      },
    },
  },
  credits: { enabled: false },
  title: {
    text: "contour-map-geographic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "26px", fontWeight: "600" },
  },
  subtitle: {
    text: "Synthetic elevation grid over the Western Alps with the state border — isolines every 300 m",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: LON_MIN - halfDLon,
    max: LON_MAX + halfDLon,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: "Longitude (°E)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.1f}°" },
  },
  yAxis: {
    min: LAT_MIN - halfDLat,
    max: LAT_MAX + halfDLat,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: "Latitude (°N)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value:.1f}°" },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [borderCasing, borderSeries,countrySeries, peakSeries, ...contourSeries],
});
