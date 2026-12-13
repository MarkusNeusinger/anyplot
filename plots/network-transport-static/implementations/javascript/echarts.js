// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const ROUTE_ID = "route_id"; // role: route_id
const DEPARTURE = "departure_time"; // role: departure_time
const ARRIVAL = "arrival_time"; // role: arrival_time
const SOURCE_X = "source_x"; // role: source_x
const SOURCE_Y = "source_y"; // role: source_y
const TARGET_X = "target_x"; // role: target_x
const TARGET_Y = "target_y"; // role: target_y
const ROUTE_TYPE = "route_type"; // role: route_type

// Data: one row per route of a regional rail network; station coordinates are
// schematic, normalized to 0..1
const stationXY = {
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
const tripRows = [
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
const data = tripRows.map(([from, to, route, dep, arr, type]) => ({
  [SOURCE]: from,
  [TARGET]: to,
  [ROUTE_ID]: route,
  [DEPARTURE]: dep,
  [ARRIVAL]: arr,
  [SOURCE_X]: stationXY[from][0],
  [SOURCE_Y]: stationXY[from][1],
  [TARGET_X]: stationXY[to][0],
  [TARGET_Y]: stationXY[to][1],
  [ROUTE_TYPE]: type,
}));

// Plot: reads only data and the constants above
// Stations: the distinct values of source and target, at their coordinates
const stations = new Map();
data.forEach((d) => {
  stations.set(d[SOURCE], [d[SOURCE_X], d[SOURCE_Y]]);
  stations.set(d[TARGET], [d[TARGET_X], d[TARGET_Y]]);
});

// Route types in order of appearance; the first (the primary tier) takes the
// brand color, the rest follow canonical palette order.
const routeTypes = [...new Set(data.map((d) => d[ROUTE_TYPE]))];
const typeColor = (type) => t.palette[routeTypes.indexOf(type) % t.palette.length];

// Curve same-pair edges apart so opposite-direction (or parallel) services
// between two stations don't sit on top of each other.
const pairKey = (d) => [d[SOURCE], d[TARGET]].sort().join("|");
const pairCounts = new Map();
data.forEach((d) => pairCounts.set(pairKey(d), (pairCounts.get(pairKey(d)) || 0) + 1));

// Layout: map normalized station coordinates to the mount, leaving room
// for the title band and edge labels at the margins.
const marginX = size.width * 0.09;
const marginTop = size.height * 0.16;
const marginBottom = size.height * 0.08;
const spanX = size.width - marginX * 2;
const spanY = size.height - marginTop - marginBottom;

const nodes = [...stations].map(([name, [x, y]]) => ({
  id: name,
  name,
  x: marginX + x * spanX,
  y: marginTop + y * spanY,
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

// A bidirectional pair shares one route id: label only the first-seen
// direction so the two arcs of the same service don't print the id twice.
// Same-pair curves spread across several curveness values so 3+ parallel
// services at a busy hub stay visually separated.
const labeledPairs = new Set();
const pairSeen = new Map();
const links = data.map((d) => {
  const key = pairKey(d);
  const showLabel = !labeledPairs.has(key);
  labeledPairs.add(key);
  const seenIndex = pairSeen.get(key) || 0;
  pairSeen.set(key, seenIndex + 1);
  const curveness = pairCounts.get(key) > 1 ? 0.18 + seenIndex * 0.1 : 0;
  return {
    source: d[SOURCE],
    target: d[TARGET],
    route: d[ROUTE_ID],
    dep: d[DEPARTURE],
    arr: d[ARRIVAL],
    category: routeTypes.indexOf(d[ROUTE_TYPE]),
    lineStyle: { color: typeColor(d[ROUTE_TYPE]), width: 2.5, curveness, opacity: 0.85 },
    label: {
      show: showLabel,
      formatter: `${d[ROUTE_ID]} | ${d[DEPARTURE]} → ${d[ARRIVAL]}`,
      fontSize: 15,
      color: t.inkSoft,
      backgroundColor: t.pageBg,
      padding: [1, 3],
    },
  };
});

// Title (length-scaled per plot-generator.md)
const titleText = "network-transport-static · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / titleText.length)));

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
      params.dataType === "edge" ? `${params.data.route} | ${params.data.dep} → ${params.data.arr}` : params.name,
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
      links,
      categories: routeTypes.map((name) => ({ name })),
      lineStyle: { curveness: 0 },
      edgeLabel: { show: true },
    },
  ],
});

// ECharts' built-in category filter only applies to graph nodes, not edges,
// and a station carries routes of more than one type. Drive the legend toggle
// explicitly: hide or show each link by the type recorded on its own category.
chart.on("legendselectchanged", (params) => {
  chart.setOption({
    series: [
      {
        links: links.map((l) => {
          const visible = params.selected[routeTypes[l.category]];
          return {
            ...l,
            lineStyle: { ...l.lineStyle, opacity: visible ? l.lineStyle.opacity : 0 },
            label: { ...l.label, show: l.label.show && visible },
          };
        }),
      },
    ],
  });
});
