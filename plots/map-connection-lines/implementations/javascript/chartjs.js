// anyplot.ai
// map-connection-lines: Connection Lines Map (Origin-Destination)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ORIGIN = "origin"; // role: label
const ORIGIN_LAT = "origin_lat"; // role: latitude
const ORIGIN_LON = "origin_lon"; // role: longitude
const DEST = "dest"; // role: label
const DEST_LAT = "dest_lat"; // role: latitude
const DEST_LON = "dest_lon"; // role: longitude
const PASSENGERS = "Passengers / route"; // role: value

// Data: global flight routes between major airports, one object per route
const AIRPORTS = {
  JFK: [40.64, -73.78], LAX: [33.94, -118.41], ORD: [41.98, -87.9], LHR: [51.47, -0.45],
  CDG: [49.01, 2.55], FRA: [50.03, 8.57], DXB: [25.25, 55.36], DEL: [28.56, 77.1],
  PEK: [40.08, 116.58], HKG: [22.31, 113.91], SIN: [1.36, 103.99], HND: [35.55, 139.78],
  SYD: [-33.95, 151.18], GRU: [-23.43, -46.47], JNB: [-26.13, 28.24],
};
const data = [
  ["JFK", "LHR", 780], ["LAX", "HND", 480], ["LHR", "DXB", 550], ["CDG", "JFK", 410],
  ["DXB", "SIN", 500], ["HND", "SYD", 300], ["GRU", "CDG", 150], ["JNB", "LHR", 350],
  ["SIN", "SYD", 320], ["PEK", "LAX", 390], ["FRA", "JFK", 460], ["ORD", "LHR", 400],
  ["DEL", "DXB", 430], ["HKG", "SIN", 370], ["LAX", "SYD", 340],
].map(([o, d, v]) => ({
  [ORIGIN]: o, [ORIGIN_LAT]: AIRPORTS[o][0], [ORIGIN_LON]: AIRPORTS[o][1],
  [DEST]: d, [DEST_LAT]: AIRPORTS[d][0], [DEST_LON]: AIRPORTS[d][1], [PASSENGERS]: v,
}));

// Plot: everything below derives from data
// Longitude/latitude double as the chart's x/y (equirectangular), so Chart.js's
// own linear scales and gridlines become the map's graticule.
const airportMap = new Map();
data.forEach((d) => {
  airportMap.set(d[ORIGIN], { code: d[ORIGIN], lat: d[ORIGIN_LAT], lon: d[ORIGIN_LON], degree: 0 });
  airportMap.set(d[DEST], { code: d[DEST], lat: d[DEST_LAT], lon: d[DEST_LON], degree: 0 });
});
const airports = [...airportMap.values()];
data.forEach((d) => {
  airportMap.get(d[ORIGIN]).degree += 1;
  airportMap.get(d[DEST]).degree += 1;
});
const passengerValues = data.map((d) => d[PASSENGERS]);
const minPassengers = Math.min(...passengerValues);
const maxPassengers = Math.max(...passengerValues);

// Simplified continent silhouettes (lon/lat polygons) — stylized geographic
// context only, not survey-accurate coastlines.
const CONTINENTS = [
  [
    [-165, 68], [-150, 71], [-125, 70], [-95, 78], [-75, 68], [-65, 60],
    [-55, 50], [-60, 45], [-70, 41], [-75, 35], [-81, 25], [-97, 26],
    [-105, 21], [-90, 14], [-83, 9], [-92, 15], [-105, 23], [-115, 30],
    [-124, 40], [-125, 49], [-135, 58],
  ],
  [
    [-77, 8], [-70, 12], [-60, 8], [-50, 0], [-35, -6], [-40, -18],
    [-48, -25], [-58, -34], [-68, -38], [-73, -45], [-75, -52], [-70, -55],
    [-66, -52], [-68, -40], [-72, -30], [-70, -18], [-72, -5], [-77, 1],
  ],
  [
    [-9, 43], [-9, 51], [-5, 58], [5, 61], [15, 58], [25, 60],
    [30, 55], [28, 46], [18, 42], [14, 38], [3, 43], [-3, 37],
  ],
  [
    [-17, 21], [-16, 15], [-10, 6], [8, 5], [9, -5], [13, -18],
    [18, -34], [26, -34], [33, -25], [35, -12], [40, -2], [48, 12],
    [43, 12], [37, 15], [33, 22], [35, 31], [25, 33], [10, 37],
    [-2, 36], [-10, 32],
  ],
  [
    [27, 41], [35, 47], [48, 55], [60, 55], [70, 58], [80, 60],
    [95, 65], [110, 70], [130, 72], [150, 68], [162, 60], [155, 52],
    [142, 45], [140, 36], [130, 33], [122, 31], [110, 21], [103, 16],
    [98, 8], [102, 3], [95, 5], [92, 15], [88, 22], [80, 8],
    [77, 20], [70, 24], [61, 25], [50, 29], [44, 33], [35, 36],
  ],
  [
    [113, -22], [122, -18], [131, -12], [137, -12], [142, -11],
    [145, -17], [153, -28], [150, -37], [143, -39], [137, -35],
    [131, -32], [123, -34], [114, -34], [113, -26],
  ],
];

const hexToRgba = (hex, alpha) => {
  const h = hex.replace("#", "");
  const r = parseInt(h.substring(0, 2), 16);
  const g = parseInt(h.substring(2, 4), 16);
  const b = parseInt(h.substring(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

const project = (chart, lon, lat) => ({
  x: chart.scales.x.getPixelForValue(lon),
  y: chart.scales.y.getPixelForValue(lat),
});

// --- Custom draw plugins -----------------------------------------------------
// Chart.js has no native geo/map chart type; the base map and the curved
// connection arcs are drawn directly with the canvas context, projected
// through the chart's own linear scales. Both run in beforeDatasetsDraw so
// the airport markers (a real Chart.js dataset) render on top.
const worldMapPlugin = {
  id: "worldMap",
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.fillStyle =
      window.ANYPLOT_THEME === "light" ? "rgba(26, 26, 23, 0.06)" : "rgba(240, 239, 232, 0.08)";
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    CONTINENTS.forEach((polygon) => {
      ctx.beginPath();
      polygon.forEach(([lon, lat], i) => {
        const p = project(chart, lon, lat);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    });
    ctx.restore();
  },
};

// Great-circle path between two points (spherical interpolation), as x = lon,
// y = lat points. A path that crosses the antimeridian is cut at +/-180 with a
// null gap, so each half ends on the map frame instead of sweeping across it.
const rad = Math.PI / 180;
const greatCircle = (lat0, lon0, lat1, lon1, steps = 80) => {
  const vec = (lat, lon) => [Math.cos(lat * rad) * Math.cos(lon * rad), Math.cos(lat * rad) * Math.sin(lon * rad), Math.sin(lat * rad)];
  const [a, b] = [vec(lat0, lon0), vec(lat1, lon1)];
  const omega = Math.acos(Math.min(1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
  const pts = [];
  for (let i = 0; i <= steps; i++) {
    const f = i / steps;
    const [ka, kb] = [Math.sin((1 - f) * omega) / Math.sin(omega), Math.sin(f * omega) / Math.sin(omega)];
    const v = [0, 1, 2].map((k) => ka * a[k] + kb * b[k]);
    const x = Math.atan2(v[1], v[0]) / rad;
    const y = Math.asin(v[2]) / rad;
    const prev = pts[pts.length - 1];
    if (prev && Math.abs(x - prev.x) > 180) {
      const edge = prev.x > 0 ? 180 : -180;
      const frac = (edge - prev.x) / (x + 360 * Math.sign(edge) - prev.x);
      const yEdge = prev.y + frac * (y - prev.y);
      pts.push({ x: edge, y: yEdge }, { x: null, y: null }, { x: -edge, y: yEdge });
    }
    pts.push({ x, y });
  }
  return pts;
};

// Translucent arcs (0.3-0.6 on the light page); the dark page needs a higher
// floor so the thin arcs still stand out from it.
const arcAlpha = (ratio) => (window.ANYPLOT_THEME === "dark" ? 0.55 : 0.3) + ratio * 0.3;
const arcWidth = (ratio) => 1.5 + ratio * 4.5;
const ratioOf = (v) => (v - minPassengers) / (maxPassengers - minPassengers);

const routeDatasets = data.map((d) => ({
  label: `${d[ORIGIN]}–${d[DEST]}`,
  data: greatCircle(d[ORIGIN_LAT], d[ORIGIN_LON], d[DEST_LAT], d[DEST_LON]),
  showLine: true,
  spanGaps: false,
  pointRadius: 0,
  pointHoverRadius: 0,
  borderWidth: arcWidth(ratioOf(d[PASSENGERS])),
  borderColor: hexToRgba(t.palette[0], arcAlpha(ratioOf(d[PASSENGERS]))),
  borderCapStyle: "round",
  order: 1,
}));

// Small legend translating arc thickness/opacity back into passenger counts;
// placed in the empty south-Pacific corner of the map so it doesn't collide
// with any airport marker or route.
const legendStops = [0, 0.5, 1].map((ratio) => ({
  ratio,
  label: `${Math.round(minPassengers + ratio * (maxPassengers - minPassengers))}`,
}));

const arcLegendPlugin = {
  id: "arcLegend",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.font = "14px sans-serif";
    const x0 = chartArea.left + 20;
    let y = chartArea.bottom - 82;
    ctx.fillStyle = t.inkSoft;
    ctx.fillText(PASSENGERS, x0, y - 16);
    legendStops.forEach((stop) => {
      ctx.lineCap = "round";
      ctx.lineWidth = arcWidth(stop.ratio);
      ctx.strokeStyle = hexToRgba(t.palette[0], arcAlpha(stop.ratio));
      ctx.beginPath();
      ctx.moveTo(x0, y);
      ctx.lineTo(x0 + 28, y);
      ctx.stroke();
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(stop.label, x0 + 36, y);
      y += 20;
    });
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Title (scale fontsize to the rendered length, see plot-generator.md) ---
const title = "Global Flight Routes · map-connection-lines · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Airports",
        data: airports.map((a) => ({ x: a.lon, y: a.lat })),
        pointRadius: airports.map((a) => 6 + a.degree * 2),
        pointHoverRadius: airports.map((a) => 8 + a.degree * 2),
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        order: 0,
      },
      ...routeDatasets,
    ],
  },
  plugins: [worldMapPlugin, arcLegendPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 16 },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize, weight: "500" },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: (ctx) =>
            ctx.datasetIndex === 0
              ? airports[ctx.dataIndex].code
              : `${ctx.dataset.label}: ${data[ctx.datasetIndex - 1][PASSENGERS]} passengers`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -180,
        max: 180,
        title: { display: true, text: "Longitude", color: t.ink, font: { size: 16 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 30,
          callback: (v) => `${v}°`,
        },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: -58,
        max: 78,
        title: { display: true, text: "Latitude", color: t.ink, font: { size: 16 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
          callback: (v) => `${v}°`,
        },
        grid: { color: t.grid },
      },
    },
  },
});
