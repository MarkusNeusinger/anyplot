// anyplot.ai
// ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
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
    { x: 30, y: 20, h: 820, s: 15 }, // the broad base of the island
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
  const rows = [];
  for (let y = 0; y <= 39.01; y += 0.6) {
    for (let x = 0; x <= 60.001; x += 0.25) {
      let h = -330;
      for (const pk of peaks) h += pk.h * Math.exp(-((x - pk.x) ** 2 + (y - pk.y) ** 2) / (2 * pk.s ** 2));
      for (const w of waves) h += w.a * Math.sin(w.fx * x + w.p) * Math.cos(w.fy * y - w.p);
      if (((x - lake.x) / lake.rx) ** 2 + ((y - lake.y) / lake.ry) ** 2 <= 1) h = lake.level;
      rows.push({
        [X_KM]: Math.round(x * 100) / 100,
        [Y_KM]: Math.round(y * 10) / 10,
        [ELEVATION]: h > 0 ? Math.round(h) : null,
      });
    }
  }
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
