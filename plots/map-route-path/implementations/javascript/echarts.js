// anyplot.ai
// map-route-path: Route Path Map
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// --- Data (in-memory, deterministic): TransAmerica-style cycling route -----
// Named waypoints along a coast-to-coast bicycle route, west to east.
const ANCHORS = [
  { name: "Astoria, OR", lon: -123.83, lat: 46.19, elev: 10 },
  { name: "Portland, OR", lon: -122.68, lat: 45.52, elev: 50 },
  { name: "The Dalles, OR", lon: -121.18, lat: 45.6, elev: 100 },
  { name: "John Day, OR", lon: -118.95, lat: 44.42, elev: 3080 },
  { name: "Baker City, OR", lon: -117.83, lat: 44.77, elev: 3451 },
  { name: "Boise, ID", lon: -116.2, lat: 43.62, elev: 2704 },
  { name: "Twin Falls, ID", lon: -114.47, lat: 42.56, elev: 3745 },
  { name: "Jackson, WY", lon: -110.76, lat: 43.48, elev: 6237 },
  { name: "Togwotee Pass, WY", lon: -110.06, lat: 43.75, elev: 9658 },
  { name: "Dubois, WY", lon: -109.62, lat: 43.53, elev: 6917 },
  { name: "Rawlins, WY", lon: -107.24, lat: 41.79, elev: 6742 },
  { name: "Hoosier Pass, CO", lon: -106.06, lat: 39.36, elev: 11542 },
  { name: "Pueblo, CO", lon: -104.61, lat: 38.25, elev: 4692 },
  { name: "Larned, KS", lon: -99.1, lat: 38.18, elev: 2016 },
  { name: "Chanute, KS", lon: -95.46, lat: 37.68, elev: 972 },
  { name: "Farmington, MO", lon: -90.42, lat: 37.78, elev: 928 },
  { name: "Elizabethtown, KY", lon: -85.86, lat: 37.69, elev: 771 },
  { name: "Berea, KY", lon: -84.3, lat: 37.57, elev: 1043 },
  { name: "Christiansburg, VA", lon: -80.41, lat: 37.13, elev: 2076 },
  { name: "Charlottesville, VA", lon: -78.48, lat: 38.03, elev: 480 },
  { name: "Yorktown, VA", lon: -76.51, lat: 37.24, elev: 10 },
];

// Fixed-seed LCG so the "raw GPS noise" is reproducible across renders.
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};

// Densify each anchor-to-anchor leg into noisy intermediate fixes, mimicking
// a real GPS track, then smooth with a moving average to clean the noise —
// the anchors themselves stay exact so the named waypoints keep their place.
const STEPS = 5;
const rawTrack = [{ ...ANCHORS[0] }];
for (let i = 0; i < ANCHORS.length - 1; i++) {
  const a = ANCHORS[i];
  const b = ANCHORS[i + 1];
  for (let s = 1; s < STEPS; s++) {
    const f = s / STEPS;
    rawTrack.push({
      lon: a.lon + (b.lon - a.lon) * f + (rand() - 0.5) * 0.05,
      lat: a.lat + (b.lat - a.lat) * f + (rand() - 0.5) * 0.05,
      elev: a.elev + (b.elev - a.elev) * f + (rand() - 0.5) * 220,
    });
  }
  rawTrack.push({ ...b });
}

const track = rawTrack.map((p, i) => {
  if (i === 0 || i === rawTrack.length - 1) return p;
  const prev = rawTrack[i - 1];
  const next = rawTrack[i + 1];
  return {
    lon: (prev.lon + p.lon + next.lon) / 3,
    lat: (prev.lat + p.lat + next.lat) / 3,
    elev: (prev.elev + p.elev + next.elev) / 3,
  };
});

const elevations = track.map((p) => p.elev);
const minElev = Math.min(...elevations);
const maxElev = Math.max(...elevations);

const routeSegments = track.slice(0, -1).map((p, i) => {
  const n = track[i + 1];
  return {
    coords: [
      [p.lon, p.lat],
      [n.lon, n.lat],
    ],
    value: (p.elev + n.elev) / 2,
  };
});

// Direction arrows every N points, rotated to the bearing of the next fix.
const ARROW_STEP = 12;
const arrowData = [];
for (let i = ARROW_STEP; i < track.length - ARROW_STEP / 2; i += ARROW_STEP) {
  const p = track[i];
  const n = track[i + 1];
  const bearing = Math.atan2(n.lon - p.lon, n.lat - p.lat) * (180 / Math.PI);
  arrowData.push({ value: [p.lon, p.lat], symbolRotate: -bearing });
}

const start = track[0];
const finish = track[track.length - 1];

// Hand-simplified continental-US coastline (lon/lat vertex list) so the route
// reads against a base map — no bundled GeoJSON or network fetch is
// available to this offline browser runtime, so this is a low-vertex
// approximation, not authoritative coastline data.
const usOutline = [
  [-124.7, 48.4], [-124, 46.2], [-124.4, 43], [-124.2, 40.4], [-122.5, 37.8],
  [-120.6, 34.6], [-118.4, 34], [-117.1, 32.5], [-114.7, 32.7], [-111, 31.3],
  [-108.2, 31.3], [-106.5, 31.8], [-104.5, 29.7], [-102.4, 29.8], [-100.5, 28.2],
  [-99.1, 26.4], [-97.2, 25.9], [-97.4, 27.8], [-94.7, 29.4], [-92, 29.6],
  [-89.4, 29], [-89, 30.2], [-86.5, 30.4], [-84.2, 30], [-82.8, 28.5],
  [-82, 26.6], [-81, 25.2], [-80.2, 25.7], [-80, 27], [-80.6, 28.8],
  [-81.4, 30.7], [-80.8, 32.2], [-78.5, 33.8], [-75.6, 35.3], [-76, 36.9],
  [-75.9, 37.5], [-75.1, 38.4], [-74, 39.7], [-74, 40.6], [-72, 41],
  [-70.7, 41.6], [-70, 41.8], [-70.9, 42.7], [-70.2, 43.7], [-68.5, 44.3],
  [-67, 44.8], [-67.8, 47.1], [-69.2, 47.4], [-70.8, 45.3], [-74.8, 45],
  [-76.5, 43.6], [-79, 43.3], [-79.1, 42.8], [-82.5, 41.7], [-83.5, 41.8],
  [-82.6, 43.9], [-82.4, 45.3], [-84.5, 46.5], [-88, 47.6], [-90, 48],
  [-95.2, 49], [-104, 49], [-123.3, 49], [-123, 48.2],
  [-124.7, 48.4],
];

// Imprint marks ramp (line on the page): sample its stops at 256 even steps.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const rampColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Init --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------
const title = "TransAmerica Bicycle Trail · map-route-path · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Simulated GPS track, Astoria OR → Yorktown VA · smoothed from noisy raw fixes · arrows show travel direction",
    left: "center",
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesType === "lines" ? `${Math.round(p.data.value).toLocaleString()} ft` : p.name,
  },
  visualMap: {
    type: "continuous",
    min: minElev,
    max: maxElev,
    seriesIndex: 1,
    orient: "vertical",
    right: 24,
    top: "middle",
    itemWidth: 14,
    itemHeight: 160,
    text: ["High elevation (ft)", "Low elevation (ft)"],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: rampColors },
    calculable: false,
    hoverLink: false,
  },
  grid: { left: 100, right: 150, top: 190, bottom: 110, containLabel: true },
  dataZoom: [
    { type: "inside", xAxisIndex: 0, filterMode: "none" },
    { type: "inside", yAxisIndex: 0, filterMode: "none" },
  ],
  xAxis: {
    type: "value",
    min: -128,
    max: -70,
    interval: 10,
    name: "Longitude",    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: (v) => `${Math.abs(v)}°W` },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: 24,
    max: 50,
    interval: 5,
    name: "Latitude",
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 13, formatter: (v) => `${v}°N` },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Landmass",
      type: "custom",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 0,
      yAxisIndex: 0,
      silent: true,
      z: 1,
      data: [0],
      renderItem: (params, api) => ({
        type: "polygon",
        shape: { points: usOutline.map((p) => api.coord(p)) },
        style: { fill: t.grid, opacity: 0.6, stroke: t.inkSoft, lineWidth: 1, strokeOpacity: 0.4 },
      }),
    },
    {
      name: "Route",
      type: "lines",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 0,
      yAxisIndex: 0,
      symbol: ["none", "none"],
      lineStyle: { width: 5, opacity: 0.9 },
      data: routeSegments,
      z: 2,
    },
    {
      name: "Direction",
      type: "scatter",
      xAxisIndex: 0,
      yAxisIndex: 0,
      silent: true,
      symbol: "triangle",
      symbolSize: 22,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 1.5, opacity: 1 },
      data: arrowData,
      z: 3,
    },
    {
      name: "Start",
      type: "scatter",
      xAxisIndex: 0,
      yAxisIndex: 0,
      symbol: "circle",
      symbolSize: 26,
      data: [{ value: [start.lon, start.lat], name: "Start" }],
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2, opacity: 1 },
      label: { show: true, formatter: "Start", position: "top", color: t.ink, fontSize: 14, fontWeight: 600 },
      z: 4,
    },
    {
      name: "Finish",
      type: "scatter",
      xAxisIndex: 0,
      yAxisIndex: 0,
      symbol: "rect",
      symbolSize: 22,
      data: [{ value: [finish.lon, finish.lat], name: "Finish" }],
      itemStyle: { color: t.palette[4], borderColor: t.pageBg, borderWidth: 2, opacity: 1 },
      label: { show: true, formatter: "Finish", position: "top", color: t.ink, fontSize: 14, fontWeight: 600 },
      z: 4,
    },
  ],
});
