// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "Departure station";  // role: source
const TARGET = "Arrival station";  // role: target
const ROUTE_ID = "Route";  // role: route_id
const DEPARTURE = "Departure time";  // role: departure_time
const ARRIVAL = "Arrival time";  // role: arrival_time
const SOURCE_X = "Departure x";  // role: source_x
const SOURCE_Y = "Departure y";  // role: source_y
const TARGET_X = "Arrival x";  // role: target_x
const TARGET_Y = "Arrival y";  // role: target_y
const ROUTE_TYPE = "Route type";  // role: route_type

// Data: a regional rail network, one row per scheduled service. Two trunk
// lines (east-west, north-south) cross at the interchange, plus three short
// branches. Coordinates are schematic (0-100, y grows upward).
const data = [
  { [SOURCE]: "Westfield", [TARGET]: "Old Town", [ROUTE_ID]: "R101", [DEPARTURE]: "07:05", [ARRIVAL]: "07:20", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 4, [SOURCE_Y]: 50, [TARGET_X]: 22, [TARGET_Y]: 50 },
  { [SOURCE]: "Old Town", [TARGET]: "Westfield", [ROUTE_ID]: "R102", [DEPARTURE]: "07:40", [ARRIVAL]: "07:55", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 22, [SOURCE_Y]: 50, [TARGET_X]: 4, [TARGET_Y]: 50 },
  { [SOURCE]: "Old Town", [TARGET]: "Central Station", [ROUTE_ID]: "R103", [DEPARTURE]: "07:25", [ARRIVAL]: "07:40", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 22, [SOURCE_Y]: 50, [TARGET_X]: 50, [TARGET_Y]: 50 },
  { [SOURCE]: "Central Station", [TARGET]: "Old Town", [ROUTE_ID]: "R104", [DEPARTURE]: "07:50", [ARRIVAL]: "08:05", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 22, [TARGET_Y]: 50 },
  { [SOURCE]: "Central Station", [TARGET]: "Riverside", [ROUTE_ID]: "R105", [DEPARTURE]: "07:45", [ARRIVAL]: "08:05", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 78, [TARGET_Y]: 50 },
  { [SOURCE]: "Riverside", [TARGET]: "Central Station", [ROUTE_ID]: "R106", [DEPARTURE]: "08:15", [ARRIVAL]: "08:35", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 78, [SOURCE_Y]: 50, [TARGET_X]: 50, [TARGET_Y]: 50 },
  { [SOURCE]: "Riverside", [TARGET]: "Eastgate", [ROUTE_ID]: "R107", [DEPARTURE]: "08:10", [ARRIVAL]: "08:30", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 78, [SOURCE_Y]: 50, [TARGET_X]: 96, [TARGET_Y]: 50 },
  { [SOURCE]: "Eastgate", [TARGET]: "Riverside", [ROUTE_ID]: "R108", [DEPARTURE]: "08:45", [ARRIVAL]: "09:05", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 96, [SOURCE_Y]: 50, [TARGET_X]: 78, [TARGET_Y]: 50 },
  { [SOURCE]: "North Junction", [TARGET]: "Summit Hill", [ROUTE_ID]: "R201", [DEPARTURE]: "07:10", [ARRIVAL]: "07:25", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 96, [TARGET_X]: 50, [TARGET_Y]: 78 },
  { [SOURCE]: "Summit Hill", [TARGET]: "North Junction", [ROUTE_ID]: "R202", [DEPARTURE]: "07:40", [ARRIVAL]: "07:55", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 78, [TARGET_X]: 50, [TARGET_Y]: 96 },
  { [SOURCE]: "Summit Hill", [TARGET]: "Central Station", [ROUTE_ID]: "R203", [DEPARTURE]: "07:30", [ARRIVAL]: "07:48", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 78, [TARGET_X]: 50, [TARGET_Y]: 50 },
  { [SOURCE]: "Central Station", [TARGET]: "Summit Hill", [ROUTE_ID]: "R204", [DEPARTURE]: "08:00", [ARRIVAL]: "08:18", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 50, [TARGET_Y]: 78 },
  { [SOURCE]: "Central Station", [TARGET]: "Lakeside", [ROUTE_ID]: "R205", [DEPARTURE]: "07:55", [ARRIVAL]: "08:12", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 50, [TARGET_Y]: 22 },
  { [SOURCE]: "Lakeside", [TARGET]: "Central Station", [ROUTE_ID]: "R206", [DEPARTURE]: "08:20", [ARRIVAL]: "08:37", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 22, [TARGET_X]: 50, [TARGET_Y]: 50 },
  { [SOURCE]: "Lakeside", [TARGET]: "Airport Terminal", [ROUTE_ID]: "R207", [DEPARTURE]: "08:15", [ARRIVAL]: "08:33", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 22, [TARGET_X]: 50, [TARGET_Y]: 4 },
  { [SOURCE]: "Airport Terminal", [TARGET]: "Lakeside", [ROUTE_ID]: "R208", [DEPARTURE]: "08:50", [ARRIVAL]: "09:08", [ROUTE_TYPE]: "Regional", [SOURCE_X]: 50, [SOURCE_Y]: 4, [TARGET_X]: 50, [TARGET_Y]: 22 },
  { [SOURCE]: "Riverside", [TARGET]: "Harbor Point", [ROUTE_ID]: "L301", [DEPARTURE]: "08:20", [ARRIVAL]: "08:42", [ROUTE_TYPE]: "Local", [SOURCE_X]: 78, [SOURCE_Y]: 50, [TARGET_X]: 90, [TARGET_Y]: 20 },
  { [SOURCE]: "Harbor Point", [TARGET]: "Riverside", [ROUTE_ID]: "L302", [DEPARTURE]: "08:55", [ARRIVAL]: "09:17", [ROUTE_TYPE]: "Local", [SOURCE_X]: 90, [SOURCE_Y]: 20, [TARGET_X]: 78, [TARGET_Y]: 50 },
  { [SOURCE]: "Old Town", [TARGET]: "Greenwood", [ROUTE_ID]: "L303", [DEPARTURE]: "07:35", [ARRIVAL]: "07:58", [ROUTE_TYPE]: "Local", [SOURCE_X]: 22, [SOURCE_Y]: 50, [TARGET_X]: 6, [TARGET_Y]: 18 },
  { [SOURCE]: "Greenwood", [TARGET]: "Old Town", [ROUTE_ID]: "L304", [DEPARTURE]: "08:05", [ARRIVAL]: "08:28", [ROUTE_TYPE]: "Local", [SOURCE_X]: 6, [SOURCE_Y]: 18, [TARGET_X]: 22, [TARGET_Y]: 50 },
  { [SOURCE]: "Lakeside", [TARGET]: "Millbrook", [ROUTE_ID]: "L305", [DEPARTURE]: "08:25", [ARRIVAL]: "08:44", [ROUTE_TYPE]: "Local", [SOURCE_X]: 50, [SOURCE_Y]: 22, [TARGET_X]: 18, [TARGET_Y]: 13 },
  { [SOURCE]: "Millbrook", [TARGET]: "Lakeside", [ROUTE_ID]: "L306", [DEPARTURE]: "08:55", [ARRIVAL]: "09:14", [ROUTE_TYPE]: "Local", [SOURCE_X]: 18, [SOURCE_Y]: 13, [TARGET_X]: 50, [TARGET_Y]: 22 },
  { [SOURCE]: "Central Station", [TARGET]: "Riverside", [ROUTE_ID]: "E401", [DEPARTURE]: "09:00", [ARRIVAL]: "09:15", [ROUTE_TYPE]: "Express", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 78, [TARGET_Y]: 50 },
  { [SOURCE]: "Central Station", [TARGET]: "Lakeside", [ROUTE_ID]: "E402", [DEPARTURE]: "09:05", [ARRIVAL]: "09:20", [ROUTE_TYPE]: "Express", [SOURCE_X]: 50, [SOURCE_Y]: 50, [TARGET_X]: 50, [TARGET_Y]: 22 },
];

// Plot: reads only data and the constants above
const TITLE = "Regional Rail Network · network-transport-static · javascript · highcharts · anyplot.ai";
const TITLE_FONT_SIZE = `${Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)))}px`;

// Stations: the distinct names of source and target, each at its own coordinates.
const stations = new Map();
data.forEach((d) => {
  stations.set(d[SOURCE], { name: d[SOURCE], x: d[SOURCE_X], y: d[SOURCE_Y], degree: 0 });
  stations.set(d[TARGET], { name: d[TARGET], x: d[TARGET_X], y: d[TARGET_Y], degree: 0 });
});
data.forEach((d) => {
  stations.get(d[SOURCE]).degree += 1;
  stations.get(d[TARGET]).degree += 1;
});
const stationList = [...stations.values()];
const maxDegree = Math.max(...stationList.map((s) => s.degree));
const routeTypes = [...new Set(data.map((d) => d[ROUTE_TYPE]))];
const typeColor = (type) => t.palette[routeTypes.indexOf(type)];

// Geometry: the schematic coordinates fill the plot area with a small inset.
const margin = { top: 118, right: 70, bottom: 66, left: 70 };
const plotW = size.width - margin.left - margin.right;
const plotH = size.height - margin.top - margin.bottom;
const NODE_R = 28;
const HUB_R = 33;
const xs = stationList.map((s) => s.x);
const ys = stationList.map((s) => s.y);
const minX = Math.min(...xs);
const maxX = Math.max(...xs);
const minY = Math.min(...ys);
const maxY = Math.max(...ys);
const INSET = 0.04;
stationList.forEach((s) => {
  const nx = INSET + ((s.x - minX) / (maxX - minX || 1)) * (1 - 2 * INSET);
  const ny = INSET + ((maxY - s.y) / (maxY - minY || 1)) * (1 - 2 * INSET);
  s.px = margin.left + nx * plotW;
  s.py = margin.top + ny * plotH;
  s.r = s.degree === maxDegree ? HUB_R : NODE_R;
});

// Edge-label backing boxes are sized from canvas text measurement rather than
// getBBox(): a freshly added Highcharts text element only reports its laid-out
// box for some labels mid-loop, so measuring on a canvas keeps every box equal.
const LABEL_FONT_SIZE = 12;
const LABEL_FONT_WEIGHT = 500;
const FONT_STACK = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
const measureCtx = document.createElement("canvas").getContext("2d");
function textWidth(text, weight, px) {
  measureCtx.font = `${weight} ${px}px ${FONT_STACK}`;
  return measureCtx.measureText(text).width;
}

// Routes between the same unordered station pair fan out into separate curves.
// The perpendicular normal comes from the sorted station order shared by the
// group, so a reverse-direction route lands on the opposite side.
const CURVE_STEP = 46;
const LABEL_PERP_STEP = 92;
const LABEL_ALONG_STEP = 46;
// Short station pairs leave little room between the midpoint and the arrow, so
// both label offsets grow as the edge gets shorter (clamped to 1 for long edges).
const REFERENCE_EDGE_LEN = 260;
const MAX_LABEL_BOOST = 2.6;
const pairGroups = new Map();
data.forEach((d) => {
  const key = [d[SOURCE], d[TARGET]].sort().join("|");
  if (!pairGroups.has(key)) pairGroups.set(key, []);
  pairGroups.get(key).push(d);
});
const edges = [];
pairGroups.forEach((group, key) => {
  const [a, b] = key.split("|");
  const pa = stations.get(a);
  const pb = stations.get(b);
  const len = Math.hypot(pb.px - pa.px, pb.py - pa.py) || 1;
  const normX = -(pb.py - pa.py) / len;
  const normY = (pb.px - pa.px) / len;
  const alongX = (pb.px - pa.px) / len;
  const alongY = (pb.py - pa.py) / len;
  const boost = Math.min(MAX_LABEL_BOOST, Math.max(1, REFERENCE_EDGE_LEN / len));
  group.forEach((d, i) => {
    const idx = group.length === 1 ? 0 : i - (group.length - 1) / 2;
    edges.push({
      d,
      normX,
      normY,
      curve: idx * CURVE_STEP,
      labelDx: (normX * LABEL_PERP_STEP + alongX * LABEL_ALONG_STEP) * idx * boost,
      labelDy: (normY * LABEL_PERP_STEP + alongY * LABEL_ALONG_STEP) * idx * boost,
    });
  });
});

// Edge-label boxes: where a box would cover an earlier one, it slides
// vertically to the nearest free spot (labels move, never the marks).
const boxes = [];
const hits = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
edges.forEach((edge) => {
  const a = stations.get(edge.d[SOURCE]);
  const b = stations.get(edge.d[TARGET]);
  edge.labelText = `${edge.d[ROUTE_ID]} | ${edge.d[DEPARTURE]}→${edge.d[ARRIVAL]}`;
  edge.boxW = textWidth(edge.labelText, LABEL_FONT_WEIGHT, LABEL_FONT_SIZE);
  edge.boxH = LABEL_FONT_SIZE * 1.3;
  edge.labelX = (a.px + b.px) / 2 + edge.labelDx;
  const baseY = (a.py + b.py) / 2 + edge.labelDy;
  const rectAt = (y) => ({ x: edge.labelX - edge.boxW / 2 - 5, y: y - edge.boxH * 0.72 - 3, w: edge.boxW + 10, h: edge.boxH + 6 });
  let step = 0;
  while (step < 12) {
    const shift = Math.ceil(step / 2) * 20 * (step % 2 ? 1 : -1);
    if (!boxes.some((o) => hits(rectAt(baseY + shift), o))) {
      edge.labelY = baseY + shift;
      break;
    }
    step += 1;
  }
  edge.labelY = edge.labelY ?? baseY;
  boxes.push(rectAt(edge.labelY));
});

// Station name labels go on the side with the widest angular gap to the
// station's own edges, among the sides that keep the label on the canvas
// and clear of every edge-label box.
const NAME_FONT_SIZE = 15;
const NAME_GAP = 16;
const SIDES = [
  { ux: 0, uy: -1 }, { ux: 1, uy: 0 }, { ux: -1, uy: 0 }, { ux: 0, uy: 1 },
  { ux: 0.7071, uy: -0.7071 }, { ux: -0.7071, uy: -0.7071 }, { ux: 0.7071, uy: 0.7071 }, { ux: -0.7071, uy: 0.7071 },
];
stationList.forEach((s) => {
  const angles = [];
  data.forEach((d) => {
    if (d[SOURCE] === s.name) angles.push(Math.atan2(stations.get(d[TARGET]).py - s.py, stations.get(d[TARGET]).px - s.px));
    if (d[TARGET] === s.name) angles.push(Math.atan2(stations.get(d[SOURCE]).py - s.py, stations.get(d[SOURCE]).px - s.px));
  });
  const w = textWidth(s.name, 600, NAME_FONT_SIZE);
  let best = null;
  SIDES.forEach((side) => {
    const cx = s.px + side.ux * (s.r + NAME_GAP);
    const cy = s.py + side.uy * (s.r + NAME_GAP);
    const left = side.ux > 0.3 ? cx : side.ux < -0.3 ? cx - w : cx - w / 2;
    const top = side.uy > 0.3 ? cy : side.uy < -0.3 ? cy - NAME_FONT_SIZE : cy - NAME_FONT_SIZE / 2;
    if (left < 10 || left + w > size.width - 10 || top < margin.top - 6 || top + NAME_FONT_SIZE > size.height - margin.bottom) return;
    if (boxes.some((o) => hits({ x: left, y: top, w, h: NAME_FONT_SIZE + 4 }, o))) return;
    const a0 = Math.atan2(side.uy, side.ux);
    const gap = Math.min(...angles.map((a) => Math.abs(Math.atan2(Math.sin(a - a0), Math.cos(a - a0)))));
    if (!best || gap > best.gap + 1e-6) best = { side, gap };
  });
  s.side = best ? best.side : SIDES[0];
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  colors: t.palette,
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        const renderer = this.renderer;

        // Edges: curved paths trimmed to the node borders, arrowhead at the target.
        edges.forEach((edge) => {
          const d = edge.d;
          const p0 = stations.get(d[SOURCE]);
          const p2 = stations.get(d[TARGET]);
          const color = typeColor(d[ROUTE_TYPE]);

          const mx = (p0.px + p2.px) / 2;
          const my = (p0.py + p2.py) / 2;
          const cx = mx + edge.normX * edge.curve;
          const cy = my + edge.normY * edge.curve;

          const s0len = Math.hypot(cx - p0.px, cy - p0.py) || 1;
          const startX = p0.px + ((cx - p0.px) / s0len) * p0.r;
          const startY = p0.py + ((cy - p0.py) / s0len) * p0.r;
          const s1len = Math.hypot(cx - p2.px, cy - p2.py) || 1;
          const tipX = p2.px + ((cx - p2.px) / s1len) * p2.r;
          const tipY = p2.py + ((cy - p2.py) / s1len) * p2.r;

          // Arrowhead: a triangle along the arrival tangent (control point -> tip).
          const alen = Math.hypot(tipX - cx, tipY - cy) || 1;
          const adirX = (tipX - cx) / alen;
          const adirY = (tipY - cy) / alen;
          const ARROW_LEN = 15;
          const ARROW_W = 8.5;
          const baseX = tipX - adirX * ARROW_LEN;
          const baseY = tipY - adirY * ARROW_LEN;

          renderer
            .path(["M", startX, startY, "Q", cx, cy, baseX, baseY])
            .attr({ stroke: color, "stroke-width": 2.5, fill: "none", opacity: 0.85, zIndex: 2 })
            .add();
          renderer
            .path([
              "M", tipX, tipY,
              "L", baseX - adirY * ARROW_W, baseY + adirX * ARROW_W,
              "L", baseX + adirY * ARROW_W, baseY - adirX * ARROW_W,
              "Z",
            ])
            .attr({ fill: color, stroke: "none", zIndex: 3 })
            .add();

          // Edge label "route | dep→arr" on a backing box, offset from the pair midpoint.
          const { labelX, labelY, labelText, boxW, boxH } = edge;
          renderer
            .rect(labelX - boxW / 2 - 5, labelY - boxH * 0.72 - 3, boxW + 10, boxH + 6, 4)
            .attr({ fill: t.elevatedBg, stroke: color, "stroke-width": 1, opacity: 0.92, zIndex: 5 })
            .add();
          renderer
            .text(labelText, labelX, labelY)
            .attr({ align: "center", zIndex: 6 })
            .css({ color: t.ink, fontSize: `${LABEL_FONT_SIZE}px`, fontWeight: String(LABEL_FONT_WEIGHT) })
            .add();
        });

        // Nodes: circle with a short code inside, full name beside it.
        stationList.forEach((s) => {
          renderer
            .circle(s.px, s.py, s.r)
            .attr({ fill: t.elevatedBg, stroke: t.ink, "stroke-width": 2.5, zIndex: 8 })
            .add();
          renderer
            .text(s.name.replace(/[^A-Za-z]/g, "").slice(0, 3).toUpperCase(), s.px, s.py + 5)
            .attr({ align: "center", zIndex: 9 })
            .css({ color: t.ink, fontSize: "13px", fontWeight: "700" })
            .add();
          const ax = s.px + s.side.ux * (s.r + NAME_GAP);
          const ay = s.py + s.side.uy * (s.r + NAME_GAP);
          renderer
            .text(s.name, ax, s.side.uy > 0.3 ? ay + NAME_FONT_SIZE - 2 : s.side.uy < -0.3 ? ay - 3 : ay + 5)
            .attr({ align: s.side.ux > 0.3 ? "left" : s.side.ux < -0.3 ? "right" : "center", zIndex: 9 })
            .css({ color: t.ink, fontSize: `${NAME_FONT_SIZE}px`, fontWeight: "600" })
            .add();
        });
      },
    },
  },
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: TITLE_FONT_SIZE, fontWeight: "600" },
  },
  subtitle: {
    text: `${stationList.length} stations · ${data.length} scheduled services — curved edges mark multiple daily services between the same stations`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  credits: { enabled: false },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: {
    enabled: true,
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: { series: { animation: false, enableMouseTracking: false } },
  series: routeTypes.map((type) => ({
    type: "line",
    name: type,
    data: [],
    color: typeColor(type),
    lineWidth: 4,
    marker: { enabled: false },
    showInLegend: true,
  })),
});
