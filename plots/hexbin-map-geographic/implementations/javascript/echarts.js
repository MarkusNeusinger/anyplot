// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants: geographic context that holds for any pickups in this area
// Rough Pacific-facing shoreline, north to south: context only, not a survey boundary.
const COASTLINE = [
  [-122.4783, 37.8199],
  [-122.5091, 37.7930],
  [-122.5107, 37.7783],
  [-122.5100, 37.7383],
  [-122.4880, 37.7080],
  [-122.4500, 37.7080],
];
// Study area: San Francisco peninsula
const LON_MIN = -122.58;
const LON_MAX = -122.33;
const LAT_MIN = 37.705;
const LAT_MAX = 37.815;
const HEX_RADIUS = 30; // hexagon size in pixels: balances detail against aggregation

// Columns: set these to your data's column names
const LON = "Longitude"; // role: lon
const LAT = "Latitude"; // role: lat
const FARE = "Fare (USD)"; // role: value

// Data: replace this block with your own records, one object per pickup
// Synthetic San Francisco taxi pickups around five neighborhood hotspots
const data = (() => {
  const hotspots = [
    { lon: -122.4014, lat: 37.7936, weight: 0.28, spread: 0.014 }, // Financial District
    { lon: -122.4194, lat: 37.7599, weight: 0.24, spread: 0.016 }, // Mission District
    { lon: -122.4348, lat: 37.806, weight: 0.18, spread: 0.012 }, // Marina & Wharf
    { lon: -122.4477, lat: 37.7692, weight: 0.16, spread: 0.014 }, // Haight-Ashbury
    { lon: -122.4869, lat: 37.7599, weight: 0.14, spread: 0.02 }, // Sunset District
  ];
  // Fixed-seed LCG (the browser has no seeded RNG)
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * rand());
  };
  const coastLon = (lat) => {
    for (let k = 1; k < COASTLINE.length; k++) {
      const [lon0, lat0] = COASTLINE[k - 1];
      const [lon1, lat1] = COASTLINE[k];
      if (lat <= lat0 && lat >= lat1) return lon0 + ((lon1 - lon0) * (lat0 - lat)) / (lat0 - lat1);
    }
    return -Infinity;
  };
  const rows = [];
  for (let i = 0; i < 2600; i++) {
    const r = rand();
    let cumulative = 0;
    let h = hotspots[hotspots.length - 1];
    for (const spot of hotspots) {
      cumulative += spot.weight;
      if (r <= cumulative) {
        h = spot;
        break;
      }
    }
    const lon = h.lon + (gaussian() * h.spread) / 0.79;
    const lat = h.lat + gaussian() * h.spread;
    const fare = 6 + Math.abs(gaussian()) * 9 + rand() * 6;
    if (lon < LON_MIN || lon > LON_MAX || lat < LAT_MIN || lat > LAT_MAX) continue;
    if (lon < coastLon(lat)) continue; // pickups happen on land, east of the coastline
    rows.push({ [LON]: lon, [LAT]: lat, [FARE]: fare });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Geographic projection (mirrors the chart's linear value axes)
const GRID = { left: 120, right: 260, top: 120, bottom: 110 };
const PLOT_W = size.width - GRID.left - GRID.right;
const PLOT_H = size.height - GRID.top - GRID.bottom;

function project(lon, lat) {
  const px = ((lon - LON_MIN) / (LON_MAX - LON_MIN)) * PLOT_W;
  const py = ((LAT_MAX - lat) / (LAT_MAX - LAT_MIN)) * PLOT_H;
  return [px, py];
}
function unproject(px, py) {
  const lon = LON_MIN + (px / PLOT_W) * (LON_MAX - LON_MIN);
  const lat = LAT_MAX - (py / PLOT_H) * (LAT_MAX - LAT_MIN);
  return [lon, lat];
}

// --- Hexagonal binning (pointy-top grid, nearest-center assignment) --------
const HEX_DX = HEX_RADIUS * Math.sqrt(3);
const HEX_DY = HEX_RADIUS * 1.5;

function nearestHexCell(px, py) {
  const rowGuess = Math.round(py / HEX_DY);
  let bestRow = rowGuess;
  let bestCol = 0;
  let bestDist = Infinity;
  for (let rowOffset = -1; rowOffset <= 1; rowOffset++) {
    const row = rowGuess + rowOffset;
    const shift = (((row % 2) + 2) % 2 === 1) ? HEX_DX / 2 : 0;
    const colGuess = Math.round((px - shift) / HEX_DX);
    for (let colOffset = -1; colOffset <= 1; colOffset++) {
      const col = colGuess + colOffset;
      const cx = col * HEX_DX + shift;
      const cy = row * HEX_DY;
      const dist = (cx - px) ** 2 + (cy - py) ** 2;
      if (dist < bestDist) {
        bestDist = dist;
        bestRow = row;
        bestCol = col;
      }
    }
  }
  const shift = (((bestRow % 2) + 2) % 2 === 1) ? HEX_DX / 2 : 0;
  return { row: bestRow, col: bestCol, cx: bestCol * HEX_DX + shift, cy: bestRow * HEX_DY };
}

const bins = new Map();
for (const d of data) {
  const [px, py] = project(d[LON], d[LAT]);
  const cell = nearestHexCell(px, py);
  const key = `${cell.row}_${cell.col}`;
  let bin = bins.get(key);
  if (!bin) {
    bin = { count: 0, fareCount: 0, sumFare: 0, cx: cell.cx, cy: cell.cy };
    bins.set(key, bin);
  }
  bin.count += 1;
  if (d[FARE] != null) {
    bin.fareCount += 1;
    bin.sumFare += d[FARE];
  }
}

const hexData = Array.from(bins.values()).map((bin) => {
  const [lon, lat] = unproject(bin.cx, bin.cy);
  return [lon, lat, bin.count, bin.fareCount ? bin.sumFare / bin.fareCount : null, bin.sumFare];
});
const maxCount = Math.max(...hexData.map((d) => d[2]));

// --- Ocean tint: fills the water side of the coastline (west of the coast) -
const OCEAN_POLYGON = [
  [LON_MIN, LAT_MAX],
  ...COASTLINE,
  [LON_MIN, LAT_MIN],
];
function renderOcean(params, api) {
  const shapePoints = OCEAN_POLYGON.map(([lon, lat]) => api.coord([lon, lat]));
  return {
    type: "polygon",
    shape: { points: shapePoints },
    style: { fill: t.palette[2], opacity: 0.2 },
    silent: true,
  };
}

// --- Custom series: draw one regular hexagon per occupied cell -------------
function renderHex(params, api) {
  const center = api.coord([api.value(0), api.value(1)]);
  const shapePoints = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (60 * i - 90);
    shapePoints.push([
      center[0] + HEX_RADIUS * Math.cos(angle),
      center[1] + HEX_RADIUS * Math.sin(angle),
    ]);
  }
  return {
    type: "polygon",
    shape: { points: shapePoints },
    style: api.style({
      fill: api.visual("color"),
      stroke: t.pageBg,
      lineWidth: 1,
      opacity: 0.65,
    }),
  };
}

// --- Title (fontsize scaled to the ~67-char baseline) -----------------------
// Sample the Imprint fields ramp at 256 even steps (visualMap takes evenly spaced colors)
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

const titleText = "SF Taxi Pickups · hexbin-map-geographic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(26 * Math.min(1, 67 / titleText.length));

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  tooltip: { trigger: "item" },
  grid: { left: GRID.left, right: GRID.right, top: GRID.top, bottom: GRID.bottom },
  visualMap: {
    type: "continuous",
    dimension: 2,
    min: 0,
    max: maxCount,
    orient: "vertical",
    right: 40,
    top: "middle",
    itemHeight: 320,
    itemWidth: 18,
    text: [`${maxCount} pickups`, "0 pickups"],
    textStyle: { color: t.inkSoft, fontSize: 16 },
    inRange: { color: even(t.seqFields) },
    calculable: false,
  },
  xAxis: {
    type: "value",
    min: LON_MIN,
    max: LON_MAX,
    name: LON,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${v.toFixed(2)}°` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: LAT_MIN,
    max: LAT_MAX,
    name: LAT,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${v.toFixed(2)}°` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    {
      name: "Ocean",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      renderItem: renderOcean,
      data: [[LON_MIN, LAT_MIN]],
      encode: { x: 0, y: 1 },
      z: 0,
    },
    {
      name: "Coastline",
      type: "line",
      coordinateSystem: "cartesian2d",
      data: COASTLINE,
      showSymbol: false,
      smooth: 0.3,
      lineStyle: { color: t.inkSoft, width: 2, opacity: 0.45 },
      z: 1,
      silent: true,
    },
    {
      name: "Pickup density",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      renderItem: renderHex,
      data: hexData,
      dimensions: ["lon", "lat", "count", "meanFare", "sumFare"],
      encode: { x: 0, y: 1, tooltip: [2, 3, 4] },
      tooltip: {
        formatter: (params) =>
          `Pickups: ${params.value[2]}<br/>Total fares: $${params.value[4].toFixed(2)}<br/>` +
          `Avg fare: $${params.value[3].toFixed(2)}<br/>` +
          `Center: ${params.value[1].toFixed(3)}°N, ${Math.abs(params.value[0]).toFixed(3)}°W`,
      },
      z: 3,
    },
  ],
});
