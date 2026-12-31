// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants: geographic context that holds for any pickups in this area
// Shoreline of San Francisco: land outlines (Pacific coast and bay side) from the US Census
// Bureau's cartographic boundary file of US counties (2023, 1:500,000), San Francisco County,
// simplified to a few dozen [lon, lat] points, clipped to the study area. One geometry serves
// as the shore line and as the edge of the water.
const SHORE = [
  [
    [-122.3777, 37.8305], [-122.3735, 37.8323], [-122.3688, 37.8313], [-122.3629, 37.8227], [-122.3643, 37.8189], [-122.3588, 37.8143],
    [-122.3608, 37.8128], [-122.3611, 37.808], [-122.3623, 37.807], [-122.3671, 37.8074], [-122.3716, 37.8094], [-122.3728, 37.8111],
    [-122.3713, 37.8147], [-122.379, 37.8269],
  ],
  [
    [-122.5145, 37.7808], [-122.5053, 37.7883], [-122.4929, 37.7879], [-122.4858, 37.7906], [-122.4803, 37.8013], [-122.4782, 37.8084],
    [-122.4768, 37.8094], [-122.4707, 37.8085], [-122.4638, 37.8047], [-122.4203, 37.8085], [-122.4095, 37.8089], [-122.4008, 37.8049],
    [-122.4011, 37.8036], [-122.3877, 37.7888], [-122.3877, 37.7768], [-122.3852, 37.7688], [-122.3869, 37.7637], [-122.3823, 37.7609],
    [-122.3813, 37.7553], [-122.3831, 37.7533], [-122.3766, 37.7521], [-122.3762, 37.7485], [-122.3678, 37.7402], [-122.3682, 37.7399],
    [-122.3738, 37.7396], [-122.3759, 37.7357], [-122.3752, 37.7347], [-122.375, 37.7339], [-122.3746, 37.7329], [-122.3733, 37.7332],
    [-122.372, 37.7342], [-122.3701, 37.7328], [-122.3674, 37.732], [-122.3662, 37.7328], [-122.3647, 37.7319], [-122.3593, 37.7286],
    [-122.3636, 37.7221], [-122.3629, 37.7181], [-122.3648, 37.7164], [-122.3793, 37.7243], [-122.3832, 37.7207], [-122.376, 37.716],
    [-122.3801, 37.7109], [-122.3788, 37.7095], [-122.3794, 37.7087], [-122.3915, 37.7098], [-122.3934, 37.7083], [-122.3951, 37.7083],
    [-122.4047, 37.7083], [-122.4054, 37.7083], [-122.4065, 37.7083], [-122.4124, 37.7083], [-122.4152, 37.7082], [-122.4162, 37.7083],
    [-122.4201, 37.7082], [-122.4239, 37.7082], [-122.4254, 37.7086], [-122.43, 37.7083], [-122.4313, 37.7082], [-122.4334, 37.7082],
    [-122.4346, 37.7081], [-122.4413, 37.7083], [-122.4421, 37.7082], [-122.4445, 37.7083], [-122.4459, 37.7082], [-122.4498, 37.7082],
    [-122.4523, 37.7081], [-122.4544, 37.7082], [-122.4649, 37.7082], [-122.4713, 37.7082], [-122.4858, 37.7081], [-122.4864, 37.7082],
    [-122.5024, 37.7081], [-122.5065, 37.7237],
  ],
];
// Study area: San Francisco peninsula
const LON_MIN = -122.58;
const LON_MAX = -122.33;
const LAT_MIN = 37.71;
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
  // Ray casting against the shoreline rings: true when a point lies on land
  const onLand = (lon, lat) =>
    SHORE.some((ring) => {
      let inside = false;
      for (let a = 0, b = ring.length - 1; a < ring.length; b = a++) {
        const [x0, y0] = ring[a];
        const [x1, y1] = ring[b];
        if (y0 > lat !== y1 > lat && lon < ((x1 - x0) * (lat - y0)) / (y1 - y0) + x0) inside = !inside;
      }
      return inside;
    });
  const rows = [];
  while (rows.length < 2400) {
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
    if (!onLand(lon, lat)) continue; // pickups start on land, never in the bay or the ocean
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

// --- Base map: water tint over the plot area, land cut out with the shoreline ---
function renderShore(params, api) {
  const [x0, y0] = api.coord([LON_MIN, LAT_MAX]);
  const [x1, y1] = api.coord([LON_MAX, LAT_MIN]);
  return {
    type: "group",
    silent: true,
    children: [
      { type: "rect", shape: { x: x0, y: y0, width: x1 - x0, height: y1 - y0 }, style: { fill: t.palette[2], opacity: 0.2 } },
      ...SHORE.map((ring) => ({
        type: "polygon",
        shape: { points: ring.map(([lon, lat]) => api.coord([lon, lat])) },
        style: { fill: t.pageBg, stroke: t.inkSoft, lineWidth: 2, opacity: 1 },
      })),
    ],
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

// --- Color bar geometry: round tick values across 0..maxCount ---------------
const BAR = { x: size.width - 210, y: size.height / 2 - 190, w: 28, h: 380 };
const TICK_STEP = 10 ** Math.floor(Math.log10(maxCount));
const BAR_TICKS = Array.from({ length: Math.floor(maxCount / TICK_STEP) + 1 }, (_, k) => k * TICK_STEP);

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
  // Colors the cells by count; the color bar itself is drawn by the graphic below
  visualMap: {
    show: false,
    type: "continuous",
    seriesIndex: 1,
    dimension: 2,
    min: 0,
    max: maxCount,
    inRange: { color: even(t.seqFields) },
  },
  graphic: [
    { type: "text", left: BAR.x - 8, top: BAR.y - 48, style: { text: "Pickups per cell", fill: t.ink, font: "500 18px sans-serif" } },
    {
      type: "rect",
      shape: { x: BAR.x, y: BAR.y, width: BAR.w, height: BAR.h },
      style: {
        fill: {
          type: "linear",
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: even(t.seqFields).map((color, k, all) => ({ offset: k / (all.length - 1), color })).reverse().map((stop, k, all) => ({ ...stop, offset: k / (all.length - 1) })),
        },
        stroke: t.inkSoft,
        lineWidth: 1,
      },
    },
    ...BAR_TICKS.flatMap((v) => {
      const y = BAR.y + BAR.h * (1 - v / maxCount);
      return [
        { type: "line", shape: { x1: BAR.x + BAR.w, y1: y, x2: BAR.x + BAR.w + 8, y2: y }, style: { stroke: t.inkSoft, lineWidth: 2 } },
        { type: "text", x: BAR.x + BAR.w + 14, y: y - 10, style: { text: String(v), fill: t.inkSoft, font: "16px sans-serif" } },
      ];
    }),
  ],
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
      name: "Shoreline",
      type: "custom",
      coordinateSystem: "cartesian2d",
      clip: true,
      renderItem: renderShore,
      data: [[LON_MIN, LAT_MIN]],
      encode: { x: 0, y: 1 },
      silent: true,
      z: 0,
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
