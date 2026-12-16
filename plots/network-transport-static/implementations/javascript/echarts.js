// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

// Columns: set these to your data's column names
const SOURCE = "From station";  // role: source
const TARGET = "To station";  // role: target
const ROUTE = "Route";  // role: route_id
const DEPARTURE = "Departure";  // role: departure_time
const ARRIVAL = "Arrival";  // role: arrival_time
const SOURCE_X = "From x";  // role: source_x
const SOURCE_Y = "From y";  // role: source_y
const TARGET_X = "To x";  // role: target_x
const TARGET_Y = "To y";  // role: target_y
const ROUTE_TYPE = "Route type";  // role: route_type

// Data: replace this block with your own records, one object per route
// (regional rail network, in memory; coordinates are schematic, 0-1)
const STATION_XY = {
  "Central Station": [0.5, 0.52],
  "North Junction": [0.5, 0.12],
  Riverside: [0.26, 0.28],
  Lakeside: [0.74, 0.22],
  Hillcrest: [0.14, 0.55],
  Parkway: [0.3, 0.82],
  Eastgate: [0.86, 0.55],
  Southport: [0.55, 0.9],
  Fairview: [0.72, 0.78],
  Millbrook: [0.92, 0.85],
};
const SERVICES = [
  ["North Junction", "Central Station", "RE10", "06:20", "06:38", "Regional"],
  ["Central Station", "North Junction", "RE10", "06:45", "07:03", "Regional"],
  ["Central Station", "Southport", "RE10", "07:05", "07:27", "Regional"],
  ["Southport", "Central Station", "RE10", "07:35", "07:57", "Regional"],
  ["Hillcrest", "Central Station", "S1", "06:40", "06:58", "Local"],
  ["Central Station", "Hillcrest", "S1", "07:05", "07:23", "Local"],
  ["Central Station", "Eastgate", "S1", "07:00", "07:20", "Local"],
  ["Eastgate", "Central Station", "S1", "07:25", "07:45", "Local"],
  ["Riverside", "Central Station", "RE20", "06:50", "07:10", "Regional"],
  ["Central Station", "Riverside", "RE20", "07:15", "07:35", "Regional"],
  ["Lakeside", "Central Station", "RE20", "06:30", "06:55", "Regional"],
  ["Central Station", "Lakeside", "RE20", "07:10", "07:35", "Regional"],
  ["Parkway", "Central Station", "S2", "06:48", "07:10", "Local"],
  ["Central Station", "Parkway", "S2", "07:15", "07:37", "Local"],
  ["Central Station", "Fairview", "S2", "07:12", "07:30", "Local"],
  ["Fairview", "Central Station", "S2", "07:36", "07:54", "Local"],
  ["Fairview", "Millbrook", "S3", "07:58", "08:13", "Local"],
  ["Millbrook", "Fairview", "S3", "08:18", "08:33", "Local"],
  ["Eastgate", "Millbrook", "S3", "07:50", "08:05", "Local"],
  ["Millbrook", "Eastgate", "S3", "08:10", "08:25", "Local"],
  ["Lakeside", "Eastgate", "EX5", "07:00", "07:28", "Express"],
  ["Riverside", "Parkway", "EX5", "06:55", "07:20", "Express"],
];
const data = SERVICES.map(([from, to, route, dep, arr, type]) => ({
  [SOURCE]: from,
  [TARGET]: to,
  [ROUTE]: route,
  [DEPARTURE]: dep,
  [ARRIVAL]: arr,
  [SOURCE_X]: STATION_XY[from][0],
  [SOURCE_Y]: STATION_XY[from][1],
  [TARGET_X]: STATION_XY[to][0],
  [TARGET_Y]: STATION_XY[to][1],
  [ROUTE_TYPE]: type,
}));

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Route types in order of appearance, coloured in Imprint order.
const routeTypes = [...new Set(data.map((d) => d[ROUTE_TYPE]))];
const typeColor = (type) => t.palette[routeTypes.indexOf(type) % t.palette.length];

// Stations are the distinct endpoints, each at the coordinates its rows carry.
const stations = new Map();
data.forEach((d) => {
  stations.set(d[SOURCE], [d[SOURCE_X], d[SOURCE_Y]]);
  stations.set(d[TARGET], [d[TARGET_X], d[TARGET_Y]]);
});
const xs = [...stations.values()].map((p) => p[0]);
const ys = [...stations.values()].map((p) => p[1]);
const minX = Math.min(...xs);
const spanDataX = Math.max(...xs) - minX || 1;
const minY = Math.min(...ys);
const spanDataY = Math.max(...ys) - minY || 1;

// Map the coordinates to the mount, leaving room for the title band and labels.
const marginX = size.width * 0.09;
const marginTop = size.height * 0.16;
const marginBottom = size.height * 0.08;
const spanX = size.width - marginX * 2;
const spanY = size.height - marginTop - marginBottom;

const nodes = [...stations].map(([name, [x, y]]) => ({
  id: name,
  name,
  x: marginX + ((x - minX) / spanDataX) * spanX,
  y: marginTop + ((y - minY) / spanDataY) * spanY,
  symbolSize: 30,
  itemStyle: { color: t.pageBg, borderColor: t.ink, borderWidth: 2.5 },
  label: {
    show: true,
    position: "right",
    distance: 10,
    color: t.ink,
    fontSize: 16,
    fontWeight: 500,
    backgroundColor: t.elevatedBg,
    padding: [3, 6],
    borderRadius: 3,
  },
}));

// Services between the same pair bow to opposite sides of the straight line
// (the curve is relative to travel direction), so both arcs stay apart.
const pairKey = (d) => [d[SOURCE], d[TARGET]].sort().join("|");
const pairCounts = new Map();
data.forEach((d) => pairCounts.set(pairKey(d), (pairCounts.get(pairKey(d)) || 0) + 1));

const links = data.map((d) => ({
  source: d[SOURCE],
  target: d[TARGET],
  route: d[ROUTE],
  dep: d[DEPARTURE],
  arr: d[ARRIVAL],
  category: routeTypes.indexOf(d[ROUTE_TYPE]),
  lineStyle: {
    color: typeColor(d[ROUTE_TYPE]),
    width: 2.5,
    // A lone service bows the other way from the twin arcs, away from the
    // busy hub, so its label stays clear of theirs.
    curveness: pairCounts.get(pairKey(d)) > 1 ? 0.2 : -0.3,
    opacity: 0.85,
  },
  label: {
    show: true,
    formatter: `${d[ROUTE]} | ${d[DEPARTURE]} → ${d[ARRIVAL]}`,
    fontSize: 15,
    color: t.inkSoft,
    backgroundColor: t.pageBg,
    padding: [1, 3],
  },
}));

// --- Title (length-scaled per plot-generator.md) ----------------------------
const titleText = "network-transport-static · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

// --- Init + option ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: size.height * 0.03,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    data: routeTypes,
    top: size.height * 0.09,
    left: "center",
    itemWidth: 22,
    itemHeight: 4,
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  color: routeTypes.map(typeColor),
  tooltip: {
    formatter: (params) =>
      params.dataType === "edge"
        ? `${params.data.route} | ${params.data.dep} → ${params.data.arr}`
        : params.name,
  },
  series: [
    {
      type: "graph",
      layout: "none",
      roam: false,
      symbol: "circle",
      edgeSymbol: ["none", "arrow"],
      edgeSymbolSize: [0, 13],
      data: nodes,
      links: links,
      categories: routeTypes.map((name) => ({ name })),
      lineStyle: { curveness: 0 },
      edgeLabel: { show: true },
    },
  ],
});

// ECharts' built-in category filter only applies to graph *nodes*, not
// edges — and a station here typically carries routes from more than one
// tier, so tagging nodes with a single category would misrepresent the
// data. Instead, drive the legend's tier toggle explicitly: hide/show each
// link by the tier recorded on its own `category` field above.
chart.on("legendselectchanged", (params) => {
  chart.setOption({
    series: [
      {
        links: links.map((l) => {
          const visible = params.selected[routeTypes[l.category]];
          return {
            ...l,
            lineStyle: { ...l.lineStyle, opacity: visible ? l.lineStyle.opacity : 0 },
            label: { ...l.label, show: visible },
          };
        }),
      },
    ],
  });
});
