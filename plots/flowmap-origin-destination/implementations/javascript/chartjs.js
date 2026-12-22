// anyplot.ai
// flowmap-origin-destination: Origin-Destination Flow Map
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-22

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

const flowValues = data.map((d) => d[FLOW]);
const minFlow = Math.min(...flowValues);
const maxFlow = Math.max(...flowValues);
const widthFor = (v) => 1.5 + ((v - minFlow) / (maxFlow - minFlow || 1)) * 7.5;
const heaviest = data.reduce((max, d) => (d[FLOW] > max[FLOW] ? d : max), data[0]);

function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Quadratic Bezier from origin to destination, sampled as points of a line
// dataset; both ends sit exactly on the two coordinates.
function arcPoints(d, steps = 40) {
  const x0 = d[ORIGIN_LON];
  const y0 = d[ORIGIN_LAT];
  const x1 = d[DEST_LON];
  const y1 = d[DEST_LAT];
  const cx = (x0 + x1) / 2 + (y1 - y0) * 0.16;
  const cy = (y0 + y1) / 2 - (x1 - x0) * 0.16;
  return Array.from({ length: steps + 1 }, (_, k) => {
    const s = k / steps;
    return {
      x: (1 - s) ** 2 * x0 + 2 * (1 - s) * s * cx + s ** 2 * x1,
      y: (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cy + s ** 2 * y1,
    };
  });
}

// Simplified contiguous-US border (static, hand-digitized low-res
// coastline/border vertices) — a light geographic reference frame.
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

// Axis limits: the flows and the basemap outline, rounded outward to whole
// multiples of the tick steps (10° longitude, 5° latitude) so the ticks are round.
const lons = [...data.flatMap((d) => [d[ORIGIN_LON], d[DEST_LON]]), ...usOutline.map((p) => p[0])];
const lats = [...data.flatMap((d) => [d[ORIGIN_LAT], d[DEST_LAT]]), ...usOutline.map((p) => p[1])];
const lonMin = Math.floor(Math.min(...lons) / 10) * 10;
const lonMax = Math.ceil(Math.max(...lons) / 10) * 10;
const latMin = Math.floor(Math.min(...lats) / 5) * 5;
const latMax = Math.ceil(Math.max(...lats) / 5) * 5;

// Callout for the heaviest corridor: a card in the empty Atlantic corner of
// the plot area, clear of every marker and arc.
const calloutPlugin = {
  id: "flowCallout",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const label = `Heaviest: ${heaviest[ORIGIN]} → ${heaviest[DEST]} (${heaviest[FLOW]}/wk)`;
    ctx.save();
    ctx.font = "bold 14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const padX = 10;
    const padY = 7;
    const boxW = ctx.measureText(label).width + padX * 2;
    const boxH = 14 + padY * 2;
    const bx = chartArea.right - boxW - 12;
    const cy = scales.y.getPixelForValue(latMin + (latMax - latMin) * 0.3);
    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(bx, cy - boxH / 2, boxW, boxH, 5);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = t.ink;
    ctx.fillText(label, bx + boxW / 2, cy);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Hub datasets: the hub itself (diamond) plus its destination cities (circles),
// sharing the hub's color so arcs and markers read as one group. They draw on top.
const hubDatasets = hubs.map((hub) => ({
  label: hub.name,
  isHub: true,
  order: 0,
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

// One line dataset per flow: width scales with the flow, alpha 0.5 keeps thin
// arcs visible under thick ones.
const arcDatasets = data.map((d) => {
  const meta = { name: `${d[ORIGIN]} → ${d[DEST]}`, detail: `${d[FLOW]} crates/week` };
  const points = arcPoints(d);
  return {
    label: meta.name,
    order: 1,
    data: points,
    pointMeta: points.map(() => meta),
    showLine: true,
    borderColor: withAlpha(t.palette[hubIndex.get(d[ORIGIN])], 0.5),
    borderWidth: widthFor(d[FLOW]),
    borderCapStyle: "round",
    pointRadius: 0,
    pointHoverRadius: 0,
    pointHitRadius: 5,
    tension: 0,
  };
});

// Quiet basemap: the contiguous-US outline as a closed, faint line dataset.
const basemapDataset = {
  label: "Contiguous US outline",
  order: 2,
  data: usOutline.map(([x, y]) => ({ x, y })),
  showLine: true,
  borderColor: withAlpha(t.inkSoft, 0.3),
  borderWidth: 1.25,
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 0,
  tension: 0,
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...hubDatasets, ...arcDatasets, basemapDataset] },
  plugins: [calloutPlugin],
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
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].isHub,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.pointMeta !== undefined,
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
