// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;
const BRAND = t.palette[0]; // Imprint palette position 1 — the one line color of every profile

// Constants
const LIFT_SPACINGS = 12; // the highest peak raises its profile by this many profile spacings
const MARGIN = { top: 96, right: 48, bottom: 64, left: 48 }; // fixed plot margins, so the page scale is known

// Columns: set these to your data's column names
const X_KM = "Distance east (km)"; // role: x_km
const Y_KM = "Distance north (km)"; // role: y_km
const ELEVATION = "Elevation (m)"; // role: elevation_m

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261224;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  // an invented island: a few Gaussian peaks on a broad base, smooth noise, and a lake below the sanatorium
  const peaks = [
    { x: 30, y: 20, h: 900, s: 11.5 }, // the broad base of the island, ending in open sea before the edge of the data
    { x: 35, y: 25, h: 1700, s: 2.6 },
    { x: 31, y: 27, h: 1100, s: 2.2 },
    { x: 40, y: 22, h: 1200, s: 2.4 },
    { x: 19, y: 20, h: 1250, s: 2.8 },
    { x: 24, y: 23, h: 800, s: 2.0 },
    { x: 46, y: 15, h: 1000, s: 2.5 },
    { x: 27, y: 32, h: 750, s: 2.2 },
    { x: 43, y: 30, h: 650, s: 2.0 },
    { x: 13, y: 14, h: 500, s: 2.2 },
  ];
  const waves = Array.from({ length: 9 }, () => ({
    a: 20 + rand() * 40,
    fx: 0.3 + rand() * 0.9,
    fy: 0.3 + rand() * 0.9,
    p: rand() * 2 * Math.PI,
  }));
  const lake = { x: 27, y: 18, rx: 3, ry: 1.5, level: 380 };
  const nx = 241;
  const ny = 66;
  const cells = [];
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const x = i * 0.25;
      const y = j * 0.6;
      let h = -330;
      for (const pk of peaks) h += pk.h * Math.exp(-((x - pk.x) ** 2 + (y - pk.y) ** 2) / (2 * pk.s ** 2));
      for (const w of waves) h += w.a * Math.sin(w.fx * x + w.p) * Math.cos(w.fy * y - w.p);
      if (((x - lake.x) / lake.rx) ** 2 + ((y - lake.y) / lake.ry) ** 2 <= 1) h = lake.level;
      cells.push(h);
    }
  }
  // open sea is the below-zero water connected to the edge of the data; a dip inland stays land at a low elevation
  const sea = new Array(nx * ny).fill(false);
  const queue = [];
  for (let k = 0; k < nx * ny; k++) {
    const i = k % nx;
    const j = Math.floor(k / nx);
    if ((i === 0 || j === 0 || i === nx - 1 || j === ny - 1) && cells[k] <= 0) {
      sea[k] = true;
      queue.push(k);
    }
  }
  while (queue.length) {
    const k = queue.pop();
    const i = k % nx;
    const j = Math.floor(k / nx);
    for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const ni = i + di;
      const nj = j + dj;
      const m = nj * nx + ni;
      if (ni >= 0 && ni < nx && nj >= 0 && nj < ny && !sea[m] && cells[m] <= 0) {
        sea[m] = true;
        queue.push(m);
      }
    }
  }
  const rows = cells.map((h, k) => ({
    [X_KM]: (k % nx) * 0.25,
    [Y_KM]: Math.round(Math.floor(k / nx) * 6) / 10,
    [ELEVATION]: sea[k] ? null : Math.max(5, Math.round(h)),
  }));
  return rows;
})();

// Plot: reads only data and the constants above
const known = data.filter((d) => d[X_KM] != null && d[Y_KM] != null);
const xs = known.map((d) => d[X_KM]);
const northings = [...new Set(known.map((d) => d[Y_KM]))].sort((a, b) => b - a); // north first, south drawn on top
// reduce instead of Math.max(...array): a spread of a large grid overflows the call stack
const extent = (values) => values.reduce(([lo, hi], v) => [Math.min(lo, v), Math.max(hi, v)], [Infinity, -Infinity]);
const [xMin, xMax] = extent(xs);
const [yMin, yMax] = extent(northings);
const spacing = (yMax - yMin) / Math.max(1, northings.length - 1) || 1;
const land = known.filter((d) => Number.isFinite(d[ELEVATION]));
const peakM = extent(land.map((d) => d[ELEVATION]))[1];
const lift = (LIFT_SPACINGS * spacing) / (peakM / 1000); // page km of y per km of height
const axisMax = extent(land.map((d) => d[Y_KM] + (d[ELEVATION] / 1000) * lift))[1] + spacing;

// vertical exaggeration: page length of 1 km of height over page length of 1 km west to east
const plotW = SIZE.width - MARGIN.left - MARGIN.right;
const plotH = SIZE.height - MARGIN.top - MARGIN.bottom;
const exaggeration = (lift * (plotH / (axisMax - yMin))) / (plotW / (xMax - xMin));

const series = northings.map((north) => ({
  name: `${north} km north`,
  threshold: north,
  data: known
    .filter((d) => d[Y_KM] === north)
    .sort((a, b) => a[X_KM] - b[X_KM])
    .map((d) => ({
      x: d[X_KM],
      y: Number.isFinite(d[ELEVATION]) ? north + (d[ELEVATION] / 1000) * lift : null,
      elevation: d[ELEVATION],
    })),
}));

const title = "Sanatorium Isle · ridgeline-terrain-map · javascript · highcharts · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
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
  title: { text: title, style: { color: t.ink, fontSize: `${titleSize}px`, fontWeight: "600" } },
  subtitle: {
    text: `An invented island, computed from Gaussian peaks and smooth noise — not a real place · ${northings.length} west-to-east profiles`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  caption: {
    text: `Vertical exaggeration ×${exaggeration.toFixed(1)} (page length of 1 km of height ÷ page length of 1 km west to east)`,
    align: "right",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: xMin, max: xMax, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: yMin, max: axisMax, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    headerFormat: "",
    pointFormatter() {
      return `${this.series.name}, ${this.x} km east<br/><b>${this.elevation} m</b>`;
    },
    style: { fontSize: "14px" },
  },
  plotOptions: {
    series: { animation: false, turboThreshold: 0 },
    area: {
      color: BRAND,
      lineColor: BRAND,
      lineWidth: 1.6,
      fillColor: t.pageBg,
      fillOpacity: 1,
      marker: { enabled: false },
      states: { hover: { lineWidthPlus: 0 }, inactive: { opacity: 1 } },
    },
  },
  series,
});
