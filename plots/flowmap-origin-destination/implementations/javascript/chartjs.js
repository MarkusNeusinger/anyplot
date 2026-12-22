// anyplot.ai
// flowmap-origin-destination: Origin-Destination Flow Map
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ORIGIN = "Origin"; // role: origin_name
const ORIGIN_LON = "Origin longitude (°)"; // role: origin_lon
const ORIGIN_LAT = "Origin latitude (°)"; // role: origin_lat
const DEST = "Destination"; // role: dest_name
const DEST_LON = "Destination longitude (°)"; // role: dest_lon
const DEST_LAT = "Destination latitude (°)"; // role: dest_lat
const FLOW = "Flow (crates/week)"; // role: flow

// Data: a logistics network — three US distribution hubs shipping crates to
// regional retail centers, plus trunk flows between the hubs in both directions.
// Replace this block with your own records, one object per flow.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const hubs = {
    "Memphis Hub": [-90.049, 35.1495],
    "Columbus Hub": [-82.9988, 39.9612],
    "Reno Hub": [-119.8138, 39.5296],
  };
  const spokes = {
    "Memphis Hub": [
      ["Atlanta", -84.388, 33.749],
      ["Miami", -80.1918, 25.7617],
      ["Charlotte", -80.8431, 35.2271],
      ["Nashville", -86.7816, 36.1627],
      ["Dallas", -96.797, 32.7767],
      ["Houston", -95.3698, 29.7604],
      ["New Orleans", -90.0715, 29.9511],
      ["St. Louis", -90.1994, 38.627],
    ],
    "Columbus Hub": [
      ["Chicago", -87.6298, 41.8781],
      ["Detroit", -83.0458, 42.3314],
      ["Pittsburgh", -79.9959, 40.4406],
      ["Boston", -71.0589, 42.3601],
      ["New York", -74.006, 40.7128],
      ["Indianapolis", -86.1581, 39.7684],
      ["Cincinnati", -84.512, 39.1031],
      ["Cleveland", -81.6944, 41.4993],
    ],
    "Reno Hub": [
      ["Seattle", -122.3321, 47.6062],
      ["Portland", -122.6765, 45.5152],
      ["Sacramento", -121.4944, 38.5816],
      ["Los Angeles", -118.2437, 34.0522],
      ["Phoenix", -112.074, 33.4484],
      ["Denver", -104.9903, 39.7392],
      ["Salt Lake City", -111.891, 40.7608],
      ["San Diego", -117.1611, 32.7157],
    ],
  };
  const rows = [];
  Object.entries(spokes).forEach(([hub, cities]) => {
    cities.forEach(([name, lon, lat]) => {
      rows.push({
        [ORIGIN]: hub,
        [ORIGIN_LON]: hubs[hub][0],
        [ORIGIN_LAT]: hubs[hub][1],
        [DEST]: name,
        [DEST_LON]: lon,
        [DEST_LAT]: lat,
        [FLOW]: Math.round(80 + rand() * 420),
      });
    });
  });
  // Independently sampled volumes per direction show the directional imbalance.
  [["Memphis Hub", "Columbus Hub"], ["Columbus Hub", "Memphis Hub"], ["Columbus Hub", "Reno Hub"],
    ["Reno Hub", "Columbus Hub"], ["Reno Hub", "Memphis Hub"], ["Memphis Hub", "Reno Hub"]].forEach(([o, d]) => {
    rows.push({
      [ORIGIN]: o,
      [ORIGIN_LON]: hubs[o][0],
      [ORIGIN_LAT]: hubs[o][1],
      [DEST]: d,
      [DEST_LON]: hubs[d][0],
      [DEST_LAT]: hubs[d][1],
      [FLOW]: Math.round(60 + rand() * 340),
    });
  });
  return rows;
})();

// Plot: reads only data and the constants above
// Hubs are the origins, in order of appearance; each takes one Imprint position.
const hubNames = [...new Set(data.map((d) => d[ORIGIN]))];
const hubIndex = new Map(hubNames.map((n, i) => [n, i]));
const hubs = hubNames.map((name, i) => {
  const row = data.find((d) => d[ORIGIN] === name);
  const out = data.filter((d) => d[ORIGIN] === name);
  return {
    name,
    lon: row[ORIGIN_LON],
    lat: row[ORIGIN_LAT],
    color: t.palette[i],
    // destinations that are not hubs themselves become city markers
    cities: out.filter((d) => !hubIndex.has(d[DEST])),
    totalFlow: out.reduce((sum, d) => sum + d[FLOW], 0),
  };
});
const flows = data.map((d) => ({
  originLon: d[ORIGIN_LON],
  originLat: d[ORIGIN_LAT],
  destLon: d[DEST_LON],
  destLat: d[DEST_LAT],
  color: t.palette[hubIndex.get(d[ORIGIN])],
  volume: d[FLOW],
  originName: d[ORIGIN],
  destName: d[DEST],
}));

const flowValues = flows.map((f) => f.volume);
const minFlow = Math.min(...flowValues);
const maxFlow = Math.max(...flowValues);
const widthFor = (v) => 1.5 + ((v - minFlow) / (maxFlow - minFlow || 1)) * 7.5;
const heaviestFlow = flows.reduce((max, f) => (f.volume > max.volume ? f : max), flows[0]);

function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// --- Simplified contiguous-US border (static, hand-digitized low-res
// coastline/border vertices) — a light geographic reference frame drawn with
// the same canvas-plugin technique, since chartjs.md forbids a geo plugin.
const usOutline = [
  [-124.7, 48.4], [-124.1, 46.9], [-124.1, 44.0], [-124.4, 42.0], [-124.4, 40.8],
  [-123.8, 39.0], [-122.4, 37.8], [-121.9, 36.6], [-120.5, 34.5], [-119.7, 34.4],
  [-118.3, 33.7], [-117.6, 33.2], [-117.2, 32.7],
  [-114.7, 32.5], [-111.0, 31.3], [-108.2, 31.3], [-106.5, 31.8],
  [-104.9, 29.5], [-102.3, 29.9], [-99.5, 26.4], [-97.4, 25.9],
  [-97.2, 27.0], [-97.4, 27.8], [-95.3, 28.9], [-93.8, 29.7],
  [-91.0, 29.1], [-89.4, 29.2], [-88.0, 30.3], [-85.6, 30.4],
  [-85.0, 29.7], [-83.5, 29.1], [-82.6, 27.8], [-81.8, 25.8],
  [-80.4, 25.2], [-80.1, 25.8], [-80.5, 28.5], [-81.5, 30.7],
  [-79.9, 32.8], [-78.6, 33.9], [-77.9, 34.2], [-76.5, 34.7],
  [-75.5, 35.2], [-76.0, 37.0], [-75.9, 38.0], [-74.9, 38.9],
  [-74.0, 39.4], [-74.0, 40.6], [-72.9, 41.3], [-71.4, 41.3],
  [-70.0, 42.3], [-70.2, 43.7], [-68.2, 44.4], [-67.0, 44.8],
  [-67.8, 47.3], [-70.3, 46.2], [-71.5, 45.0], [-73.3, 45.0],
  [-76.2, 44.0], [-79.2, 43.3], [-82.4, 41.7], [-83.1, 42.3],
  [-82.4, 43.6], [-84.5, 46.5], [-87.9, 48.0], [-89.6, 48.0],
  [-92.3, 48.6], [-95.2, 49.0], [-104.0, 49.0], [-114.0, 49.0],
  [-117.0, 49.0], [-122.8, 49.0], [-123.2, 48.5], [-124.7, 48.4],
];

const basemapPlugin = {
  id: "basemap",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const { x, y } = scales;
    ctx.save();
    ctx.beginPath();
    usOutline.forEach(([lon, lat], i) => {
      const px = x.getPixelForValue(lon);
      const py = y.getPixelForValue(lat);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = withAlpha(t.inkSoft, 0.3);
    ctx.stroke();
    ctx.restore();
  },
};

// --- Custom plugin: draw curved flow arcs beneath the city markers ---------
// Uses only the chart's own scales + canvas context (core Chart.js plugin
// hooks), not a community geo/flow chart-type plugin.
const flowArcsPlugin = {
  id: "flowArcs",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const { x, y } = scales;
    ctx.save();
    flows.forEach((f) => {
      const x0 = x.getPixelForValue(f.originLon);
      const y0 = y.getPixelForValue(f.originLat);
      const x1 = x.getPixelForValue(f.destLon);
      const y1 = y.getPixelForValue(f.destLat);
      const dx = x1 - x0;
      const dy = y1 - y0;
      const dist = Math.hypot(dx, dy) || 1;
      const bow = dist * 0.16;
      const cx = (x0 + x1) / 2 - (dy / dist) * bow;
      const cy = (y0 + y1) / 2 + (dx / dist) * bow;
      ctx.beginPath();
      ctx.moveTo(x0, y0);
      ctx.quadraticCurveTo(cx, cy, x1, y1);
      ctx.lineWidth = widthFor(f.volume);
      ctx.lineCap = "round";
      ctx.strokeStyle = withAlpha(f.color, 0.5);
      ctx.stroke();
      // Cache the arc's midpoint (t=0.5 on the quadratic Bezier) so the
      // callout plugin can label the heaviest corridor without recomputing.
      f.midX = 0.25 * x0 + 0.5 * cx + 0.25 * x1;
      f.midY = 0.25 * y0 + 0.5 * cy + 0.25 * y1;
    });
    ctx.restore();
  },
};

// --- Custom plugin: callout label on the single heaviest corridor ----------
const calloutPlugin = {
  id: "flowCallout",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const label = `Heaviest: ${heaviestFlow.originName} → ${heaviestFlow.destName} (${heaviestFlow.volume}/wk)`;
    ctx.save();
    ctx.font = "bold 13px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const metrics = ctx.measureText(label);
    const padX = 8;
    const padY = 5;
    const boxW = metrics.width + padX * 2;
    const boxH = 13 + padY * 2;
    const bx = heaviestFlow.midX - boxW / 2;
    const by = heaviestFlow.midY - boxH / 2;
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(bx, by, boxW, boxH, 5);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = t.ink;
    ctx.fillText(label, heaviestFlow.midX, heaviestFlow.midY);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets: one per hub — the hub itself (diamond) plus its destination
// cities (circles), sharing the hub's color so arcs and markers read as one group.
const datasets = hubs.map((hub) => ({
  label: hub.name,
  data: [{ x: hub.lon, y: hub.lat }, ...hub.cities.map((d) => ({ x: d[DEST_LON], y: d[DEST_LAT] }))],
  pointMeta: [
    { name: hub.name, detail: `${hub.totalFlow} crates/week outbound` },
    ...hub.cities.map((d) => ({ name: d[DEST], detail: `${d[FLOW]} crates/week from ${hub.name}` })),
  ],
  backgroundColor: hub.color,
  borderColor: t.pageBg,
  borderWidth: 1.5,
  pointStyle: ["rectRot", ...hub.cities.map(() => "circle")],
  pointRadius: [15, ...hub.cities.map(() => 7)],
  pointHoverRadius: [17, ...hub.cities.map(() => 9)],
  showLine: false,
}));

// Axis limits: the flows and the basemap outline, with one degree of margin.
const lons = [...flows.flatMap((f) => [f.originLon, f.destLon]), ...usOutline.map((p) => p[0])];
const lats = [...flows.flatMap((f) => [f.originLat, f.destLat]), ...usOutline.map((p) => p[1])];
const lonMin = Math.floor(Math.min(...lons)) - 1;
const lonMax = Math.ceil(Math.max(...lons)) + 1;
const latMin = Math.floor(Math.min(...lats)) - 1;
const latMax = Math.ceil(Math.max(...lats)) + 1;

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [basemapPlugin, flowArcsPlugin, calloutPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "flowmap-origin-destination · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        callbacks: {
          title: (items) => items[0].dataset.pointMeta[items[0].dataIndex].name,
          label: (item) => item.dataset.pointMeta[item.dataIndex].detail,
        },
      },
    },
    scales: {
      x: {
        min: lonMin,
        max: lonMax,
        title: { display: true, text: "Longitude (°)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 10 },
        grid: { color: t.grid },
      },
      y: {
        min: latMin,
        max: latMax,
        title: { display: true, text: "Latitude (°)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 5 },
        grid: { color: t.grid },
      },
    },
  },
});
